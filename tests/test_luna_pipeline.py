"""End-to-end verification tests for LUNA data pipeline and initial models."""
import numpy as np
import csv
import json
import sys
import unittest
from pathlib import Path
REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "components" / "mastery_tracker"))
sys.path.insert(0, str(REPO_ROOT / "components" / "scoring_engine"))

from bkt_model import (
    BKTMasteryTracker,
    BKTParams,
    compute_roc_auc
)
from session_tracker import SessionMasteryTracker
from dag_scorer import score_telemetry_session  # noqa: E402

sys.path.insert(0, str(REPO_ROOT))
from data.scripts.rag_search import (  # noqa: E402
    search_afad_rules,
    search_combined_knowledge,
    search_disaster_situations,
    search_real_scenarios,
)

from run_session_assessment import assess_sessions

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
        self.assertTrue(
            all(
                p.p_guess <= 0.25 and p.p_slip <= 0.20
                for p in tracker.skill_params.values()
            )
        )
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

    def test_system_event_does_not_award_points(self):
        session = {
            "scenario": "earthquake",
            "events": [
                {
                    "t_sec": 12.0,
                    "action_id": "SHAKING_STOPPED",
                    "is_error": False
                }
            ]
        }

        report = score_telemetry_session(session)

        self.assertEqual(report["final_score"], 0.0)
        self.assertEqual(report["order_violations"], [])
    def test_repeated_critical_errors_are_grouped(self):
        session = {
            "scenario": "earthquake",
            "events": [
                {
                    "t_sec": t,
                    "action_id": "EVACUATE_EXIT",
                    "zone": "exit_door",
                    "is_error": True
                }
                for t in (1.0, 1.2, 1.5, 3.0)
            ]
        }

        report = score_telemetry_session(session)

        self.assertEqual(len(report["critical_errors"]), 4)
        self.assertEqual(report["penalized_error_count"], 2)
        self.assertEqual(report["suppressed_repeat_count"], 2)
        self.assertEqual(report["total_penalty"], 50.0)
    def test_critical_error_gate(self):
        for scenario in ("earthquake", "fire"):
            for count, expected in [(0, True), (1, True), (2, False)]:
                with self.subTest(scenario=scenario, count=count):
                    session = {
                        "scenario": scenario,
                        "events": [
                            {
                                "t_sec": float(i * 2),
                                "action_id": "EVACUATE_EXIT",
                                "zone": "exit_door",
                                "is_error": True
                            }
                            for i in range(count)
                        ]
                    }

                    report = score_telemetry_session(session)

                    self.assertEqual(
                        report["critical_error_gate_passed"],
                        expected
                    )
    def test_skill_observations(self):
        for scenario in ("earthquake", "fire"):
            with self.subTest(scenario=scenario):
                path = (
                    REPO_ROOT / "data" / "samples"
                    / f"{scenario}_session_sample.json"
                )

                session = json.loads(
                    path.read_text(encoding="utf-8")
                )

                report = score_telemetry_session(session)
                observations = report["skill_observations"]

                self.assertEqual(len(observations), 3)

                self.assertTrue(
                    all(o["correct"] == 1 for o in observations)
                )

        empty_report = score_telemetry_session({
            "scenario": "earthquake",
            "events": []
        })

        self.assertEqual(
            empty_report["skill_observations"], []
        )
    def test_personal_mastery_updates(self):
        model = BKTMasteryTracker()

        model.skill_params["eq_safe_evacuation"] = BKTParams()

        tracker = SessionMasteryTracker(model)

        first = {
            "user_id": "user_1",
            "session_id": "session_1",
            "skill_observations": [
                {
                    "skill_id": "eq_safe_evacuation",
                    "correct": 0
                }
            ]
        }

        result_1 = tracker.record_session(
            first, "2026-12-19T12:00:00Z"
        )

        duplicate = tracker.record_session(
            first, "2026-12-19T12:00:00Z"
        )

        self.assertEqual(result_1, duplicate)
        self.assertEqual(duplicate["session_count"], 1)

        second = {
            "user_id": "user_1",
            "session_id": "session_2",
            "skill_observations": [
                {
                    "skill_id": "eq_safe_evacuation",
                    "correct": 1
                }
            ]
        }

        result_2 = tracker.record_session(
            second, "2026-12-19T12:05:00Z"
        )

        self.assertEqual(result_2["session_count"], 2)

        self.assertGreater(
            result_2["mastery_by_skill"]["eq_safe_evacuation"],
            result_1["mastery_by_skill"]["eq_safe_evacuation"]
        )

        other_user = tracker.get_mastery("user_2")

        self.assertEqual(other_user["session_count"], 0)
    def test_end_to_end_assessment(self):
        sessions = []

        for scenario in ("earthquake", "fire"):
            path = (
                REPO_ROOT / "data" / "samples"
                / f"{scenario}_session_sample.json"
            )

            sessions.append(
                json.loads(path.read_text(encoding="utf-8"))
            )

        result = assess_sessions(
            [sessions[1], sessions[0], sessions[0]]
        )

        self.assertEqual(len(result["sessions"]), 2)

        for report in result["sessions"]:
            self.assertEqual(report["final_score"], 100.0)

        mastery = result["personal_mastery"][0]

        self.assertEqual(mastery["session_count"], 2)
        self.assertEqual(len(mastery["mastery_by_skill"]), 6)

        self.assertTrue(
            all(
                count == 1
                for count in mastery["observations_by_skill"].values()
            )
        )
    def test_roc_auc_with_tied_predictions(self):
        y_true = np.array([0, 1, 0, 1])
        y_score = np.array([0.5, 0.5, 0.5, 0.5])

        self.assertAlmostEqual(
            compute_roc_auc(y_true, y_score),
            0.5
        )

    def test_real_life_scenarios_dataset_and_provenance(self) -> None:
        scenarios_path = REPO_ROOT / "data" / "scenarios" / "real_life_scenarios.json"
        self.assertTrue(scenarios_path.exists())
        dataset = json.loads(scenarios_path.read_text(encoding="utf-8"))
        items = dataset.get("scenarios", [])
        self.assertEqual(len(items), 20)

        eq_items = [s for s in items if s["scenario"] == "earthquake"]
        fire_items = [s for s in items if s["scenario"] == "fire"]
        self.assertEqual(len(eq_items), 10)
        self.assertEqual(len(fire_items), 10)

        for item in items:
            self.assertTrue(item["narrator"])
            self.assertTrue(item["event_name"])
            self.assertTrue(item["event_date"])
            self.assertTrue(item["location"])
            self.assertTrue(item["survivor_testimony_summary"])
            self.assertGreaterEqual(len(item["verified_quotes"]), 1)
            self.assertGreaterEqual(len(item["human_behavior_timeline"]), 1)
            self.assertGreaterEqual(len(item["afad_rules_alignment"]), 1)
            self.assertGreaterEqual(len(item["training_lessons_tr"]), 1)
            url = item["source"]["url"]
            self.assertTrue(url.startswith("https://"))
            self.assertNotIn("vertexaisearch.cloud.google.com", url)
            ref = item.get("telemetry_session_ref")
            if ref:
                self.assertTrue((REPO_ROOT / ref).exists(), f"Missing telemetry ref: {ref}")

    def test_disaster_situations_dataset_and_cross_references(self) -> None:
        situations_path = REPO_ROOT / "data" / "scenarios" / "disaster_situations.json"
        self.assertTrue(situations_path.exists())
        dataset = json.loads(situations_path.read_text(encoding="utf-8"))
        situations = dataset.get("situations", [])
        self.assertEqual(len(situations), 20)
        self.assertEqual(len([s for s in situations if s["scenario"] == "earthquake"]), 10)
        self.assertEqual(len([s for s in situations if s["scenario"] == "fire"]), 10)

        scenario_ids = {
            s["scenario_id"]
            for s in json.loads(
                (REPO_ROOT / "data" / "scenarios" / "real_life_scenarios.json").read_text(encoding="utf-8")
            )["scenarios"]
        }
        categories = {s["situation_category"] for s in situations}
        self.assertTrue({"uyurken_yatakta", "mutfakta", "arac_trafikte"}.issubset(categories))

        for sit in situations:
            self.assertTrue(sit["initial_cues_and_perception"])
            self.assertGreaterEqual(len(sit["key_physical_hazards"]), 2)
            self.assertGreaterEqual(len(sit["correct_actions_step_by_step"]), 3)
            self.assertGreaterEqual(len(sit["critical_mistakes_to_avoid"]), 2)
            self.assertGreaterEqual(len(sit["official_references"]), 1)
            for ref in sit["official_references"]:
                self.assertTrue(ref["url"].startswith("https://"))
                self.assertNotIn("vertexaisearch.cloud.google.com", ref["url"])
            for rel_id in sit.get("related_real_cases", []):
                self.assertIn(rel_id, scenario_ids)

    def test_real_life_telemetry_sessions_schema_and_scoring(self) -> None:
        import jsonschema

        schema = json.loads(
            (REPO_ROOT / "data" / "schemas" / "telemetry_session.schema.json").read_text(encoding="utf-8")
        )
        session_files = sorted((REPO_ROOT / "data" / "scenarios" / "telemetry_sessions").glob("*.json"))
        self.assertEqual(len(session_files), 12)

        sessions = []
        reports_by_id = {}
        for path in session_files:
            session = json.loads(path.read_text(encoding="utf-8"))
            jsonschema.validate(instance=session, schema=schema)
            report = score_telemetry_session(
                session,
                rag_chunks_path=REPO_ROOT / "data" / "processed" / "real_scenarios_rag_chunks.jsonl",
            )
            self.assertGreater(len(report["rag_grounding_refs"]), 0)
            sessions.append(session)
            reports_by_id[session["session_id"]] = report

        self.assertEqual(len(reports_by_id["eq_real_mete_deniz_premature_exit"]["critical_errors"]), 1)
        self.assertLess(reports_by_id["eq_real_mete_deniz_premature_exit"]["final_score"], 50.0)
        self.assertEqual(reports_by_id["eq_real_kazuko_office_evac"]["final_score"], 100.0)
        self.assertEqual(reports_by_id["eq_sit_sleeping_night_cover"]["final_score"], 100.0)
        self.assertEqual(reports_by_id["fire_sit_sleeping_closed_door_check"]["final_score"], 100.0)
        self.assertGreater(reports_by_id["fire_real_orhan_empty_extinguisher"]["final_score"], 80.0)

        assessed = assess_sessions(sessions)
        self.assertEqual(len(assessed["sessions"]), 12)
        self.assertEqual(assessed["personal_mastery"][0]["session_count"], 12)

    def test_real_scenarios_rag_indexes_and_search(self) -> None:
        import chromadb
        import faiss

        chunks_path = REPO_ROOT / "data" / "processed" / "real_scenarios_rag_chunks.jsonl"
        chunks = [json.loads(ln) for ln in chunks_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        self.assertEqual(len(chunks), 40)
        self.assertEqual({c["scenario"] for c in chunks}, {"earthquake", "fire"})

        faiss_index = faiss.read_index(str(REPO_ROOT / "data" / "processed" / "real_scenarios_faiss.index"))
        self.assertEqual(faiss_index.ntotal, len(chunks))

        chroma_client = chromadb.PersistentClient(
            path=str(REPO_ROOT / "data" / "processed" / "real_scenarios_chroma")
        )
        col = chroma_client.get_collection("real_disaster_scenarios")
        self.assertEqual(col.count(), len(chunks))

        sit_chunks_path = REPO_ROOT / "data" / "processed" / "disaster_situations_rag_chunks.jsonl"
        sit_chunks = [json.loads(ln) for ln in sit_chunks_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        self.assertEqual(len(sit_chunks), 40)
        self.assertEqual({c["scenario"] for c in sit_chunks}, {"earthquake", "fire"})

        sit_faiss = faiss.read_index(str(REPO_ROOT / "data" / "processed" / "disaster_situations_faiss.index"))
        self.assertEqual(sit_faiss.ntotal, len(sit_chunks))

        sit_chroma = chromadb.PersistentClient(
            path=str(REPO_ROOT / "data" / "processed" / "disaster_situations_chroma")
        ).get_collection("disaster_situations")
        self.assertEqual(sit_chroma.count(), len(sit_chunks))

        queries = [
            ("Deprem anında dışarı kaçmaya çalışan kişinin başına ne geldi?", "earthquake"),
            ("Kapı sıcaksa ve merdiven dumanlıysa ıslak havlu ile ne yapıldı?", "fire"),
        ]
        for query, scenario in queries:
            for backend in ("hybrid", "faiss", "chroma", "lexical"):
                hits = search_real_scenarios(query, top_k=3, scenario=scenario, backend=backend)
                self.assertEqual(len(hits), 3, f"Expected top-3 for backend={backend}, query={query}")
                self.assertTrue(all(h["text"] and h.get("narrator") and h.get("source_url") for h in hits))

        sit_queries = [
            ("Gece uyurken yatakta depreme yakalanırsam ne yapmalıyım?", "earthquake"),
            ("Mutfakta kızgın yağ yangını çıkarsa su dökülür mü?", "fire"),
        ]
        for query, scenario in sit_queries:
            for backend in ("hybrid", "faiss", "chroma", "lexical"):
                hits = search_disaster_situations(query, top_k=3, scenario=scenario, backend=backend)
                self.assertEqual(len(hits), 3, f"Expected top-3 situations for backend={backend}, query={query}")
                self.assertTrue(all(h["text"] and h.get("situation_id") for h in hits))

        combined = search_combined_knowledge("Depremde uyurken masanın veya yatağın yanında koruma", top_k=9, scenario="earthquake")
        source_types = {item["source_type"] for item in combined}
        self.assertEqual(source_types, {"afad_rule", "real_survivor_scenario", "disaster_situation"})


if __name__ == "__main__":
    unittest.main()
