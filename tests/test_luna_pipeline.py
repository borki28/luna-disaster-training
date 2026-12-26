"""End-to-end verification tests for LUNA data pipeline and initial models."""

import csv
import json
import sys
import unittest
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "components" / "mastery_tracker"))
sys.path.insert(0, str(REPO_ROOT / "components" / "scoring_engine"))

from bkt_model import BKTMasteryTracker, BKTParams, compute_roc_auc
from dag_scorer import score_telemetry_session
from session_tracker import SessionMasteryTracker

sys.path.insert(0, str(REPO_ROOT))
from run_session_assessment import assess_sessions

from data.scripts.rag_search import (
    search_afad_rules,
    search_combined_knowledge,
    search_disaster_situations,
    search_real_scenarios,
)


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
        self.assertTrue(all(p.p_guess <= 0.25 and p.p_slip <= 0.20 for p in tracker.skill_params.values()))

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
                {
                    "t_sec": 4.0,
                    "action_id": "EVACUATE_EXIT",
                    "zone": "exit_door",
                    "is_error": True,
                    "details": "Exited during shaking",
                },
            ],
        }
        report = score_telemetry_session(bad_eq)
        self.assertEqual(report["final_score"], 0.0)
        self.assertEqual(len(report["critical_errors"]), 1)

    def test_system_event_does_not_award_points(self):
        session = {
            "scenario": "earthquake",
            "events": [{"t_sec": 12.0, "action_id": "SHAKING_STOPPED", "is_error": False}],
        }

        report = score_telemetry_session(session)

        self.assertEqual(report["final_score"], 0.0)
        self.assertEqual(report["order_violations"], [])

    def test_repeated_critical_errors_are_grouped(self):
        session = {
            "scenario": "earthquake",
            "events": [
                {"t_sec": t, "action_id": "EVACUATE_EXIT", "zone": "exit_door", "is_error": True}
                for t in (1.0, 1.2, 1.5, 3.0)
            ],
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
                            {"t_sec": float(i * 2), "action_id": "EVACUATE_EXIT", "zone": "exit_door", "is_error": True}
                            for i in range(count)
                        ],
                    }

                    report = score_telemetry_session(session)

                    self.assertEqual(report["critical_error_gate_passed"], expected)

    def test_skill_observations(self):
        for scenario in ("earthquake", "fire"):
            with self.subTest(scenario=scenario):
                path = REPO_ROOT / "data" / "samples" / f"{scenario}_session_sample.json"

                session = json.loads(path.read_text(encoding="utf-8"))

                report = score_telemetry_session(session)
                observations = report["skill_observations"]

                self.assertEqual(len(observations), 3)

                self.assertTrue(all(o["correct"] == 1 for o in observations))

        empty_report = score_telemetry_session({"scenario": "earthquake", "events": []})

        self.assertEqual(empty_report["skill_observations"], [])

    def test_personal_mastery_updates(self):
        model = BKTMasteryTracker()

        model.skill_params["eq_safe_evacuation"] = BKTParams()

        tracker = SessionMasteryTracker(model)

        first = {
            "user_id": "user_1",
            "session_id": "session_1",
            "skill_observations": [{"skill_id": "eq_safe_evacuation", "correct": 0}],
        }

        result_1 = tracker.record_session(first, "2026-12-19T12:00:00Z")

        duplicate = tracker.record_session(first, "2026-12-19T12:00:00Z")

        self.assertEqual(result_1, duplicate)
        self.assertEqual(duplicate["session_count"], 1)

        second = {
            "user_id": "user_1",
            "session_id": "session_2",
            "skill_observations": [{"skill_id": "eq_safe_evacuation", "correct": 1}],
        }

        result_2 = tracker.record_session(second, "2026-12-19T12:05:00Z")

        self.assertEqual(result_2["session_count"], 2)

        self.assertGreater(
            result_2["mastery_by_skill"]["eq_safe_evacuation"], result_1["mastery_by_skill"]["eq_safe_evacuation"]
        )

        other_user = tracker.get_mastery("user_2")

        self.assertEqual(other_user["session_count"], 0)

    def test_end_to_end_assessment(self):
        sessions = []

        for scenario in ("earthquake", "fire"):
            path = REPO_ROOT / "data" / "samples" / f"{scenario}_session_sample.json"

            sessions.append(json.loads(path.read_text(encoding="utf-8")))

        result = assess_sessions([sessions[1], sessions[0], sessions[0]])

        self.assertEqual(len(result["sessions"]), 2)

        for report in result["sessions"]:
            self.assertEqual(report["final_score"], 100.0)

        mastery = result["personal_mastery"][0]

        self.assertEqual(mastery["session_count"], 2)
        self.assertEqual(len(mastery["mastery_by_skill"]), 6)

        self.assertTrue(all(count == 1 for count in mastery["observations_by_skill"].values()))

    def test_roc_auc_with_tied_predictions(self):
        y_true = np.array([0, 1, 0, 1])
        y_score = np.array([0.5, 0.5, 0.5, 0.5])

        self.assertAlmostEqual(compute_roc_auc(y_true, y_score), 0.5)

    def test_voice_gateway_vad_and_turn_taking(self):
        from components.voice_gateway.vad import TurnTakingTracker, VoiceActivityDetector

        vad = VoiceActivityDetector()
        silence = np.zeros(480, dtype=np.float32)
        self.assertFalse(vad.analyze_frame(silence).is_speech)

        # Synthetic 300 Hz voice-band frame at 16 kHz (480 samples = 30 ms)
        t = np.arange(480, dtype=np.float32) / 16000.0
        voiced = 0.25 * np.sin(2.0 * np.pi * 300.0 * t)
        res = vad.analyze_frame(voiced)
        self.assertTrue(res.is_speech)
        self.assertGreater(res.speech_prob, 0.5)

        tracker = TurnTakingTracker(min_speech_ms=60, end_silence_ms=90)
        tracker.update(True, frame_ms=30, assistant_speaking=True)
        ev = tracker.update(True, frame_ms=30, assistant_speaking=True)
        self.assertTrue(ev["speaking"])
        self.assertTrue(ev["barge_in"])
        for _ in range(2):
            self.assertFalse(tracker.update(False, frame_ms=30)["turn_complete"])
        self.assertTrue(tracker.update(False, frame_ms=30)["turn_complete"])

    def test_voice_gateway_turkish_asr_metrics_and_fleurs(self):
        from components.voice_gateway.asr import (
            compute_cer,
            compute_wer,
            load_fleurs_tr_summary,
            normalize_turkish_speech,
        )

        self.assertEqual(normalize_turkish_speech("İSTANBUL IŞIK!"), "istanbul ışık")
        self.assertEqual(compute_wer("Çök kapan tutun.", "çök kapan tutun"), 0.0)
        self.assertGreater(compute_wer("çök kapan tutun", "çök bekle tutun"), 0.0)
        self.assertEqual(compute_cer("afad", "afad"), 0.0)

        summary = load_fleurs_tr_summary()
        self.assertTrue(summary["available"])
        self.assertGreaterEqual(summary["utterances"], 500)

    def test_voice_gateway_afad_assistant_and_commands(self):
        from components.voice_gateway.assistant import handle_voice_query

        cmd = handle_voice_query("Yangın senaryosunu başlat", state={"scenario": "earthquake"})
        self.assertEqual(cmd["client_action"], "scenario:fire")

        crouch = handle_voice_query("Hemen çömel", state={"scenario": "fire"})
        self.assertEqual(crouch["client_action"], "crouch")

        hint = handle_voice_query(
            "Şimdi ne yapmalıyım?",
            state={"scenario": "earthquake", "completed_actions": ["MOVE_AWAY_FROM_WINDOW"], "shaking_active": True},
        )
        self.assertEqual(hint["client_action"], "hint")
        self.assertIn("Çök", hint["speech_text"])

        elev = handle_voice_query("Depremde asansöre binebilir miyim?", state={"scenario": "earthquake"})
        self.assertIn("asansör", elev["speech_text"].lower())
        self.assertGreater(len(elev["citations"]), 0)
        self.assertTrue(elev["guardian"]["passed"])

    def test_guardian_blocks_unsafe_advice_and_hallucinations(self):
        from components.guardian.validator import validate_text

        unsafe = validate_text("Depremde hızlı çıkmak için asansörü kullan ve balkondan atla.")
        self.assertFalse(unsafe.passed)
        self.assertEqual(unsafe.status, "CORRECTED")
        rule_ids = {v["rule_id"] for v in unsafe.violations}
        self.assertIn("NO_ELEVATOR_IN_DISASTER", rule_ids)
        self.assertIn("NO_JUMPING_BALCONY_WINDOW", rule_ids)
        self.assertIn("asansör kesinlikle kullanılmaz", unsafe.sanitized_text.lower())

        fake_cite = validate_text(
            "Merdivenlerden in.",
            citations=[{"chunk_id": "FAKE_CHUNK_999", "source_pdf": "Fake.pdf"}],
            allowed_chunk_ids={"REAL_CHUNK_1"},
        )
        self.assertFalse(fake_cite.passed)
        self.assertEqual(fake_cite.violations[0]["rule_id"], "UNGROUNDED_CITATION")

        inconsistent = validate_text("Mükemmel, hatasız bir tahliye oldu!", critical_gate_passed=False)
        self.assertFalse(inconsistent.passed)
        self.assertEqual(inconsistent.violations[0]["rule_id"], "INCONSISTENT_PRAISE")

        safe = validate_text(
            "Afet sırasında asansör kesinlikle kullanılmaz; merdiven kullan.",
            citations=[{"chunk_id": "REAL_CHUNK_1", "source_pdf": "AFAD.pdf"}],
            allowed_chunk_ids={"REAL_CHUNK_1"},
        )
        self.assertTrue(safe.passed)
        self.assertEqual(safe.grounded_citation_count, 1)

    def test_debrief_agent_reverse_and_guardian_grounded(self):
        from components.debrief_agent.debrief import generate_debrief

        bad_session = {
            "session_id": "debrief_err_001",
            "user_id": "test_u",
            "scenario": "earthquake",
            "events": [
                {"t_sec": 0.0, "action_id": "SIM_START", "zone": "center", "is_error": False},
                {
                    "t_sec": 3.0,
                    "action_id": "USE_ELEVATOR",
                    "zone": "hallway_elevator",
                    "is_error": True,
                    "details": "Asansör kullanıldı",
                },
            ],
        }
        report = score_telemetry_session(bad_session)
        debrief = generate_debrief(report, use_llm=False)
        self.assertTrue(debrief["guardian"]["passed"])
        self.assertGreater(debrief["guardian"]["grounded_citation_count"], 0)
        self.assertGreater(len(debrief["coaching_items"]), 0)
        self.assertTrue(debrief["reflective_question"])
        self.assertTrue(debrief["coaching_items"][0]["citation"]["source_pdf"])

    def test_scenario_lab_s15_to_s18_pipeline(self):
        from components.scenario_lab.bootstrap import run_synthetic_bootstrap
        from components.scenario_lab.compiler import compile_scenario
        from components.scenario_lab.critic import evaluate_scenario
        from components.scenario_lab.player_agent import simulate_player_session

        for sc in ("earthquake", "fire"):
            spec = compile_scenario(scenario=sc, difficulty="advanced")
            self.assertEqual(spec["scenario"], sc)
            self.assertEqual(spec["difficulty"], "advanced")

            expert_session = simulate_player_session(spec, persona="expert", seed=7)
            self.assertGreater(len(expert_session["pose_samples"]), 5)
            self.assertEqual(score_telemetry_session(expert_session)["final_score"], 100.0)

            critic = evaluate_scenario(spec)
            self.assertTrue(critic["approved"])
            self.assertEqual(critic["quality_score"], 100.0)
            self.assertGreaterEqual(critic["discrimination_gap"], 40.0)

        boot = run_synthetic_bootstrap(students_per_persona=2, difficulty="standard")
        self.assertEqual(boot["total_students"], 8)
        self.assertEqual(boot["total_sessions"], 16)
        self.assertGreater(boot["total_skill_observations"], 20)
        self.assertIn("roc_auc", boot["bkt_bootstrap_metrics"])

    def test_training_orchestrator_s19_and_institutional_analytics_s20(self):
        import tempfile

        from components.analytics.institutional import build_institutional_analytics, export_students_csv
        from components.analytics.orchestrator import list_training_runs, run_training_pipeline

        with tempfile.TemporaryDirectory() as tmp:
            runs_path = Path(tmp) / "model_runs.json"
            run = run_training_pipeline(include_external=True, students_per_persona=2, runs_file=runs_path)
            self.assertEqual(len(run["benchmarks"]), 4)
            self.assertTrue(all("roc_auc" in b["metrics"] for b in run["benchmarks"]))
            self.assertEqual(len(list_training_runs(runs_path)), 1)

        analytics = build_institutional_analytics()
        self.assertEqual(analytics["component"], "S20 Institutional Analytics")
        self.assertEqual(len(analytics["skill_breakdown"]), 6)
        csv_text = export_students_csv()
        self.assertIn("user_id,session_count,avg_score,critical_errors,scenarios_covered,risk_level", csv_text)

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

        chroma_client = chromadb.PersistentClient(path=str(REPO_ROOT / "data" / "processed" / "real_scenarios_chroma"))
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

        combined = search_combined_knowledge(
            "Depremde uyurken masanın veya yatağın yanında koruma", top_k=9, scenario="earthquake"
        )
        source_types = {item["source_type"] for item in combined}
        self.assertEqual(source_types, {"afad_rule", "real_survivor_scenario", "disaster_situation"})

    def test_ai_director_adaptive_coaching_and_realism_injects(self) -> None:
        from components.ai_director.director import evaluate_director_tick

        # 1) High-risk window exposure during shaking -> calm coaching intervention
        risk_dec = evaluate_director_tick(
            {
                "scenario": "earthquake",
                "elapsed_sec": 4.5,
                "shaking_active": True,
                "posture": "stand",
                "dist_window": 0.9,
                "dist_desk": 3.5,
                "completed_actions": [],
                "fired_injects": [],
                "recent_poses": [
                    {"t_sec": 3.0, "yaw_deg": 0, "speed_mps": 0.0, "is_crouching": False},
                    {"t_sec": 4.5, "yaw_deg": 10, "speed_mps": 0.0, "is_crouching": False},
                ],
            }
        )
        self.assertEqual(risk_dec["cognitive_state"], "HIGH_RISK_EXPOSURE")
        self.assertEqual(risk_dec["inject_event"], "COACH_CALM_INTERVENTION")
        self.assertIn("masa", risk_dec["coach_message"].lower())

        # 2) Capable/mastering player after shaking stops -> realistic unexpected aftershock inject
        aftershock_dec = evaluate_director_tick(
            {
                "scenario": "earthquake",
                "elapsed_sec": 16.5,
                "shaking_active": False,
                "door_opened": False,
                "posture": "stand",
                "dist_window": 4.2,
                "dist_desk": 2.4,
                "completed_actions": ["MOVE_AWAY_FROM_WINDOW", "DROP_COVER_HOLD", "SHAKING_STOPPED", "CHECK_HAZARDS"],
                "fired_injects": ["INJECT_BLACKOUT"],
                "mastery_by_skill": {"eq_drop_cover_hold": 0.88, "eq_hazard_check": 0.85, "eq_safe_evacuation": 0.82},
                "recent_poses": [
                    {"t_sec": 15.0, "yaw_deg": 10, "speed_mps": 1.6, "is_crouching": False},
                    {"t_sec": 16.5, "yaw_deg": 15, "speed_mps": 1.5, "is_crouching": False},
                ],
            }
        )
        self.assertEqual(aftershock_dec["inject_event"], "INJECT_AFTERSHOCK")
        self.assertGreater(aftershock_dec["inject_payload"]["duration_sec"], 2.0)

        # 3) Fire dense smoke escalation
        fire_dec = evaluate_director_tick(
            {
                "scenario": "fire",
                "elapsed_sec": 8.5,
                "fire_extinguished": False,
                "posture": "crouch",
                "dist_fire": 2.8,
                "completed_actions": ["TRIGGER_FIRE_ALARM", "CROUCH_BELOW_SMOKE"],
                "fired_injects": [],
                "real_case": {"dense_smoke": True},
                "recent_poses": [
                    {"t_sec": 7.0, "yaw_deg": 20, "speed_mps": 1.1, "is_crouching": True},
                    {"t_sec": 8.5, "yaw_deg": 25, "speed_mps": 1.2, "is_crouching": True},
                ],
            }
        )
        self.assertEqual(fire_dec["inject_event"], "INJECT_SMOKE_SURGE")

    def test_real_life_case_3d_compiler_and_bkt_recommender(self) -> None:
        from components.scenario_lab.compiler import compile_real_case_scenario, recommend_real_case_for_mastery
        from components.scenario_lab.critic import evaluate_scenario

        spec = compile_real_case_scenario("eq_real_01_rumeysa_yalcinkaya")
        self.assertEqual(spec["scenario"], "earthquake")
        self.assertIn("variation_3d", spec)
        self.assertEqual(spec["variation_3d"]["theme"], "night_storm")
        self.assertEqual(spec["real_case"]["narrator"], "Rümeysa Yalçınkaya (27)")

        critic = evaluate_scenario(spec)
        self.assertTrue(critic["approved"])

        rec = recommend_real_case_for_mastery(
            {"eq_drop_cover_hold": 0.92, "fire_smoke_evacuation": 0.28, "fire_pass_extinguisher": 0.75}
        )
        self.assertEqual(rec["recommended_for_skill"], "fire_smoke_evacuation")
        self.assertEqual(rec["scenario"], "fire")
        self.assertIn("variation_3d", rec)

    def test_behavioral_profile_and_context_aware_voice_coach(self) -> None:
        from components.debrief_agent.debrief import generate_debrief
        from components.session_analysis import summarize
        from components.voice_gateway.assistant import handle_voice_query

        session = {
            "duration_sec": 18.0,
            "events": [
                {"t_sec": 0.0, "action_id": "SIM_START", "is_error": False},
                {"t_sec": 6.5, "action_id": "DROP_COVER_HOLD", "is_error": False},
            ],
            "pose_samples": [
                {
                    "t_sec": 0.0,
                    "x": 0.0,
                    "z": -2.5,
                    "yaw_deg": 0.0,
                    "speed_mps": 0.0,
                    "is_crouching": False,
                    "hazard_distance_m": 1.5,
                },
                {
                    "t_sec": 3.0,
                    "x": 0.1,
                    "z": -2.4,
                    "yaw_deg": 45.0,
                    "speed_mps": 0.1,
                    "is_crouching": False,
                    "hazard_distance_m": 1.6,
                },
                {
                    "t_sec": 6.0,
                    "x": -1.0,
                    "z": -2.2,
                    "yaw_deg": -35.0,
                    "speed_mps": 1.2,
                    "is_crouching": False,
                    "hazard_distance_m": 1.8,
                },
            ],
        }
        metrics = summarize(session)
        self.assertIn("panic_jitter_index", metrics)
        self.assertIn("behavioral_profile_tr", metrics)
        self.assertGreaterEqual(metrics["hazard_exposure_sec"], 5.0)

        debrief = generate_debrief(
            {
                "scenario": "earthquake",
                "final_score": 78.0,
                "completed_actions": ["DROP_COVER_HOLD"],
                "missing_actions": ["EVACUATE_EXIT"],
            },
            metrics=metrics,
            use_llm=False,
        )
        self.assertIsNotNone(debrief["behavioral_profile"])
        self.assertIn("Davranışsal profil", debrief["behavioral_profile"]["summary_tr"])

        v_blackout = handle_voice_query(
            "Şimdi ne yapmalıyım?",
            state={"scenario": "earthquake", "shaking_active": False, "blackout_active": True, "flashlight_on": False},
        )
        self.assertIn("fener", v_blackout["speech_text"].lower())

        v_aftershock = handle_voice_query(
            "Şimdi ne yapmalıyım?",
            state={"scenario": "earthquake", "shaking_active": False, "aftershock_active": True},
        )
        self.assertIn("artçı", v_aftershock["speech_text"].lower())

    def test_branching_crisis_dag_paths_and_real_case_twists(self) -> None:
        from components.scenario_lab.compiler import compile_real_case_scenario

        # 1) Hot-door Shelter-in-Place branch completes Fire DAG at 100/100!
        shelter_session = {
            "session_id": "fire_branch_hot_door",
            "user_id": "test_user",
            "scenario": "fire",
            "duration_sec": 34.0,
            "events": [
                {"t_sec": 0.0, "action_id": "SIM_START", "is_error": False},
                {"t_sec": 4.0, "action_id": "TRIGGER_FIRE_ALARM", "is_error": False},
                {"t_sec": 6.0, "action_id": "CROUCH_BELOW_SMOKE", "is_error": False},
                {"t_sec": 12.0, "action_id": "EXTINGUISHER_EMPTY_BYPASS", "is_error": False},
                {"t_sec": 18.0, "action_id": "CHECK_DOOR_TEMP", "is_error": False},
                {"t_sec": 22.0, "action_id": "SEAL_DOOR_GAP", "is_error": False},
                {"t_sec": 30.0, "action_id": "SIGNAL_AT_WINDOW", "is_error": False},
            ],
        }
        report = score_telemetry_session(shelter_session)
        self.assertEqual(report["final_score"], 100.0)
        self.assertEqual(report["branch_path"], "shelter_in_place_hot_door")
        self.assertIn("EVACUATE_EXIT", report["completed_actions"])
        self.assertIn("USE_EXTINGUISHER", report["completed_actions"])
        self.assertIn("SEAL_DOOR_GAP", report["positive_reflexes"])
        self.assertIn("SIGNAL_AT_WINDOW", report["positive_reflexes"])

        # 2) Opening a hot door anyway triggers a -25 critical error penalty
        bad_hot_door = {
            "session_id": "fire_branch_hot_door_fail",
            "user_id": "test_user",
            "scenario": "fire",
            "duration_sec": 25.0,
            "events": [
                {"t_sec": 0.0, "action_id": "SIM_START", "is_error": False},
                {"t_sec": 4.0, "action_id": "TRIGGER_FIRE_ALARM", "is_error": False},
                {"t_sec": 12.0, "action_id": "CHECK_DOOR_TEMP", "is_error": False},
                {"t_sec": 14.0, "action_id": "HOT_DOOR_OPENED", "is_error": True, "details": "Sıcak kapı açıldı"},
            ],
        }
        bad_report = score_telemetry_session(bad_hot_door)
        self.assertEqual(bad_report["penalized_error_count"], 1)
        self.assertGreaterEqual(bad_report["total_penalty"], 25.0)

        # 3) Compiled real-life cases activate authentic crisis twists
        esenyurt = compile_real_case_scenario("fire_real_06_orhan_coban")
        self.assertTrue(esenyurt["variation_3d"]["crisisTwists"]["emptyExtinguisher"])

        kartalkaya = compile_real_case_scenario("fire_real_04_alper_erken")
        self.assertTrue(kartalkaya["variation_3d"]["crisisTwists"]["hotDoor"])

    def test_s6_gmm_persona_encoder_and_s9_s10_adaptive_copilot(self) -> None:
        from components.ai_director.director import evaluate_director_tick
        from components.hint_policy.adaptive_copilot import compile_hint_policy, evaluate_runtime_hint
        from components.persona_encoder.gmm_persona import encode_behavioral_persona

        # S6 Soft-GMM distinguishes hasty vs hesitant vs thorough operators
        hesitant = encode_behavioral_persona(
            mean_speed_mps=0.2, hesitation_sec=5.5, panic_index=0.25, hazard_exposure=0.3
        )
        self.assertEqual(hesitant["dominant_persona"], "hesitant")
        self.assertAlmostEqual(sum(hesitant["posteriors"].values()), 1.0, places=2)

        hasty = encode_behavioral_persona(
            mean_speed_mps=3.2, hesitation_sec=0.3, panic_index=0.35, hazard_exposure=0.45
        )
        self.assertEqual(hasty["dominant_persona"], "hasty")

        thorough = encode_behavioral_persona(
            mean_speed_mps=1.6, hesitation_sec=0.6, panic_index=0.1, hazard_exposure=0.05
        )
        self.assertEqual(thorough["dominant_persona"], "thorough")

        # S9 First-Hint Delay Equation: hasty gets longer delay than hesitant
        pol_hasty = compile_hint_policy(mean_mastery=0.6, persona_posteriors=hasty["posteriors"])
        pol_hesit = compile_hint_policy(mean_mastery=0.6, persona_posteriors=hesitant["posteriors"])
        self.assertGreater(pol_hasty["first_hint_delay_sec"], pol_hesit["first_hint_delay_sec"])

        # S9 Assistance Fading for high-mastery learner
        pol_master = compile_hint_policy(mean_mastery=0.92, persona_posteriors=thorough["posteriors"])
        self.assertTrue(pol_master["fading_active"])
        self.assertEqual(pol_master["max_unsolicited_level"], 1)

        # S10 Graduated Ladder L0 -> L1 -> L2 -> L3 + Cooldown
        l0_cool = evaluate_runtime_hint(
            policy=pol_hesit,
            next_step_id="DROP_COVER_HOLD",
            hesitation_sec=6.0,
            hazard_exposure=0.2,
            seconds_since_last_hint=5.0,
        )
        self.assertEqual(l0_cool["level"], 0)
        self.assertTrue(l0_cool["cooldown_blocked"])

        l1 = evaluate_runtime_hint(
            policy=pol_hesit,
            next_step_id="DROP_COVER_HOLD",
            hesitation_sec=pol_hesit["first_hint_delay_sec"] * 0.7,
            hazard_exposure=0.2,
            seconds_since_last_hint=20.0,
        )
        self.assertEqual(l1["level"], 1)
        self.assertEqual(l1["target_object"], "desk")

        l2 = evaluate_runtime_hint(
            policy=pol_hesit,
            next_step_id="DROP_COVER_HOLD",
            hesitation_sec=pol_hesit["first_hint_delay_sec"] + 1.0,
            hazard_exposure=0.2,
            seconds_since_last_hint=20.0,
        )
        self.assertEqual(l2["level"], 2)

        l3 = evaluate_runtime_hint(
            policy=pol_master,
            next_step_id="DROP_COVER_HOLD",
            hesitation_sec=0.5,
            hazard_exposure=0.85,
            seconds_since_last_hint=2.0,
        )
        self.assertEqual(l3["level"], 3)  # Hard safety override bypasses cooldown & fading!

        # End-to-end AI Director includes persona + hint_policy + runtime_hint
        tick = evaluate_director_tick(
            {
                "scenario": "earthquake",
                "elapsed_sec": 6.0,
                "shaking_active": True,
                "posture": "stand",
                "dist_window": 3.0,
                "completed_actions": [],
                "fired_injects": [],
                "recent_poses": [
                    {"t_sec": 1.0, "yaw_deg": 0, "speed_mps": 0.0, "is_crouching": False},
                    {"t_sec": 6.0, "yaw_deg": 5, "speed_mps": 0.0, "is_crouching": False},
                ],
            }
        )
        self.assertIn("persona", tick)
        self.assertIn("hint_policy", tick)
        self.assertIn("runtime_hint", tick)

    def test_s4_forgetting_s5_irt_elo_s7_weakness_s8_curriculum_pipeline(self) -> None:
        from components.calibration_service.irt_elo import calibrate_trainee_proficiency, irt_2pl_probability
        from components.curriculum_planner.planner import plan_adaptive_curriculum
        from components.mastery_tracker.session_tracker import SessionMasteryTracker, fit_demo_model
        from components.weakness_predictor.predictor import predict_scenario_failure_risk, predict_skill_weaknesses

        # S4 Forgetting-Aware BKT: 14-day gap decays mastery toward p_init
        tracker = SessionMasteryTracker(fit_demo_model())
        tracker.record_session(
            {
                "user_id": "decay_student",
                "session_id": "s1",
                "skill_observations": [{"skill_id": "eq_drop_cover_hold", "correct": 1}],
            },
            "2026-12-01T10:00:00Z",
        )
        fresh = tracker.get_mastery("decay_student", as_of_utc="2026-12-01T12:00:00Z")
        decayed = tracker.get_mastery("decay_student", as_of_utc="2026-12-20T12:00:00Z")
        self.assertGreater(
            fresh["mastery_by_skill"]["eq_drop_cover_hold"], decayed["mastery_by_skill"]["eq_drop_cover_hold"]
        )
        self.assertGreater(decayed["forgetting_risk_by_skill"]["eq_drop_cover_hold"], 0.0)

        # S5 Hybrid 2PL-IRT + Surprise-Proportional Dynamic Elo
        self.assertGreater(irt_2pl_probability(1.2, 0.2), 0.7)
        self.assertLess(irt_2pl_probability(-1.0, 0.5), 0.2)
        cal = calibrate_trainee_proficiency(
            [
                ({"scenario": "earthquake", "final_score": 95.0, "critical_error_gate_passed": True}, {}),
                ({"scenario": "fire", "final_score": 20.0, "critical_error_gate_passed": False}, {}),
            ]
        )
        self.assertGreater(cal["theta_by_scenario"]["earthquake"], cal["theta_by_scenario"]["fire"])
        self.assertGreater(cal["last_dynamic_k"]["fire"], 24.0)

        # S7 Graph-Regularized Weakness Predictor
        weak = predict_skill_weaknesses(
            {
                "eq_drop_cover_hold": 0.9,
                "eq_hazard_check": 0.85,
                "eq_safe_evacuation": 0.88,
                "fire_alarm_alert": 0.25,
                "fire_pass_extinguisher": 0.30,
                "fire_smoke_evacuation": 0.55,
            },
            forgetting_risk_by_skill={"fire_alarm_alert": 0.08},
        )
        self.assertEqual(weak["top_weakness_skill"], "fire_alarm_alert")
        risk = predict_scenario_failure_risk(
            scenario_beta=0.8,
            target_skills=["fire_alarm_alert", "fire_pass_extinguisher"],
            weakness_by_skill=weak["weakness_by_skill"],
            theta_u=cal["theta_by_scenario"]["fire"],
            crisis_twist_count=1,
        )
        self.assertGreater(risk, 0.5)

        # S8 Prerequisite-Gated Flow + Contextual UCB Curriculum Planner
        plan = plan_adaptive_curriculum(
            mastery_by_skill={
                "eq_drop_cover_hold": 0.9,
                "eq_hazard_check": 0.88,
                "eq_safe_evacuation": 0.9,
                "fire_alarm_alert": 0.25,
                "fire_pass_extinguisher": 0.30,
                "fire_smoke_evacuation": 0.45,
            },
            theta_by_scenario=cal["theta_by_scenario"],
            total_sessions=3,
        )
        self.assertEqual(plan["recommended"]["scenario"], "fire")
        self.assertIn("2PL-IRT", plan["rationale_tr"])
        self.assertEqual(len(plan["top_3_candidates"]), 3)


if __name__ == "__main__":
    unittest.main()
