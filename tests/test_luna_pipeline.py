"""End-to-end verification tests for LUNA data pipeline and initial models."""

import csv
import json
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "components" / "mastery_tracker"))
sys.path.insert(0, str(REPO_ROOT / "components" / "scoring_engine"))

from bkt_model import BKTMasteryTracker  # noqa: E402
from dag_scorer import score_telemetry_session  # noqa: E402

sys.path.insert(0, str(REPO_ROOT))
from data.scripts.rag_search import search_afad_rules  # noqa: E402


class TestLunaPipeline(unittest.TestCase):
    def test_artifacts_and_afad_pdfs_exist(self) -> None:
        self.assertTrue((REPO_ROOT / "artifacts" / "LUNA_SLR_Method_Dataset_Plan.pdf").exists())
        self.assertTrue((REPO_ROOT / "data" / "afad-pdfs" / "AFAD_Deprem_Egitim_Rehberi_Sample.pdf").exists())
        self.assertTrue((REPO_ROOT / "data" / "afad-pdfs" / "AFAD_Yangin_Egitim_Rehberi_Sample.pdf").exists())
        sources_path = REPO_ROOT / "data" / "afad-pdfs" / "sources.json"
        self.assertTrue(sources_path.exists())
        sources = json.loads(sources_path.read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(sources), 5)
        for entry in sources:
            self.assertTrue((REPO_ROOT / "data" / "afad-pdfs" / entry["filename"]).exists())

    def test_rag_chunks_populated(self) -> None:
        chunks_path = REPO_ROOT / "data" / "processed" / "afad_rag_chunks.jsonl"
        lines = [json.loads(x) for x in chunks_path.read_text(encoding="utf-8").splitlines() if x.strip()]
        scenarios = {c["scenario"] for c in lines}
        topics = {c.get("topic") for c in lines}
        self.assertGreaterEqual(len(lines), 500)
        self.assertEqual(scenarios, {"earthquake", "fire"})
        self.assertTrue({"earthquake", "fire", "evacuation", "first_aid"}.issubset(topics))

    def test_rag_vector_indexes_and_search_top3(self) -> None:
        import chromadb
        import faiss

        chunks_path = REPO_ROOT / "data" / "processed" / "afad_rag_chunks.jsonl"
        num_chunks = sum(1 for ln in chunks_path.read_text(encoding="utf-8").splitlines() if ln.strip())
        faiss_index = faiss.read_index(str(REPO_ROOT / "data" / "processed" / "afad_faiss.index"))
        self.assertEqual(faiss_index.ntotal, num_chunks)

        chroma_client = chromadb.PersistentClient(path=str(REPO_ROOT / "data" / "processed" / "afad_chroma"))
        col = chroma_client.get_collection("afad_rules")
        self.assertEqual(col.count(), num_chunks)

        queries = [
            ("Deprem anında pencere kenarından uzaklaşıp Çök-Kapan-Tutun nasıl yapılır?", "earthquake"),
            ("Küçük yangında söndürme tüpü PASS yöntemi pimi çek alev tabanı", "fire"),
            ("Tahliye sırasında asansör kullanılmamalı merdivenle toplanma alanı", None),
            ("Deprem sonrası kanama yaralı ilk yardım müdahalesi", None),
        ]
        for query, scenario in queries:
            for backend in ("hybrid", "faiss", "chroma", "lexical"):
                hits = search_afad_rules(query, top_k=3, scenario=scenario, backend=backend)
                self.assertEqual(len(hits), 3, f"Expected top-3 for backend={backend}, query={query}")
                self.assertTrue(all(h["text"] and h["source_pdf"] for h in hits))

    def test_external_datasets_samples_and_bkt_compatibility(self) -> None:
        import pandas as pd

        self.assertTrue((REPO_ROOT / "data" / "DATA_CARDS.md").exists())
        expected = [
            ("ednet_kt1_sample", 1000, {"user_id", "item_id", "skill_id", "correct", "timestamp", "elapsed_ms"}),
            ("assistments_2012_sample", 1000, {"user_id", "item_id", "skill_id", "correct", "elapsed_ms"}),
            ("vreed_multimodal_sample", 300, {"sample_id", "quad_cat", "emotion_quadrant", "ecg_Bpm", "gsr_Mean"}),
            ("fleurs_tr_sample", 500, {"utterance_id", "split", "file_name", "raw_transcription", "transcription"}),
        ]
        for stem, min_rows, req_cols in expected:
            csv_path = REPO_ROOT / "data" / "samples" / f"{stem}.csv"
            pq_path = REPO_ROOT / "data" / "samples" / f"{stem}.parquet"
            self.assertTrue(csv_path.exists(), f"Missing {csv_path}")
            self.assertTrue(pq_path.exists(), f"Missing {pq_path}")
            df_pq = pd.read_parquet(pq_path)
            self.assertGreaterEqual(len(df_pq), min_rows)
            self.assertTrue(req_cols.issubset(set(df_pq.columns)))

        # Verify EdNet-KT1 & ASSISTments samples plug cleanly into BKTMasteryTracker
        for kt_file in ("ednet_kt1_sample.csv", "assistments_2012_sample.csv"):
            with (REPO_ROOT / "data" / "samples" / kt_file).open("r", encoding="utf-8") as f:
                rows = list(csv.DictReader(f))[:400]
            tracker = BKTMasteryTracker().fit(rows)
            metrics, _ = tracker.evaluate(rows)
            self.assertGreater(metrics["num_interactions"], 0)

    def test_bkt_mastery_tracker_baseline(self) -> None:
        csv_path = REPO_ROOT / "data" / "samples" / "mock_kt_interactions.csv"
        with csv_path.open("r", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        users = sorted({r["user_id"] for r in rows})
        train_u = set(users[: int(len(users) * 0.8)])
        train_rows = [r for r in rows if r["user_id"] in train_u]
        test_rows = [r for r in rows if r["user_id"] not in train_u]

        tracker = BKTMasteryTracker().fit(train_rows)
        metrics, avg_mastery = tracker.evaluate(test_rows)
        self.assertGreater(metrics["roc_auc"], 0.65)
        self.assertEqual(len(avg_mastery), 6)

    def test_scoring_engine_earthquake_and_fire(self) -> None:
        rag_path = REPO_ROOT / "data" / "processed" / "afad_rag_chunks.jsonl"
        for fname in ("earthquake_session_sample.json", "fire_session_sample.json"):
            session = json.loads((REPO_ROOT / "data" / "samples" / fname).read_text(encoding="utf-8"))
            report = score_telemetry_session(session, rag_chunks_path=rag_path)
            self.assertEqual(report["final_score"], 100.0)
            self.assertEqual(report["missing_actions"], [])
            self.assertGreater(len(report["rag_grounding_refs"]), 0)

    def test_scoring_engine_penalizes_critical_error(self) -> None:
        bad_eq = {
            "session_id": "eq_bad_001",
            "user_id": "test_u",
            "scenario": "earthquake",
            "events": [
                {"t_sec": 0.0, "action_id": "SIM_START", "zone": "center", "is_error": False},
                {"t_sec": 4.0, "action_id": "EVACUATE_EXIT", "zone": "exit_door", "is_error": True, "details": "Exited during shaking"},
            ],
        }
        report = score_telemetry_session(bad_eq)
        self.assertEqual(report["final_score"], 0.0)
        self.assertEqual(len(report["critical_errors"]), 1)


if __name__ == "__main__":
    unittest.main()
