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
from run_session_assessment import assess_sessions

class TestLunaPipeline(unittest.TestCase):
    def test_artifacts_and_afad_pdfs_exist(self) -> None:
        self.assertTrue((REPO_ROOT / "artifacts" / "LUNA_SLR_Method_Dataset_Plan.pdf").exists())
        self.assertTrue((REPO_ROOT / "data" / "afad-pdfs" / "AFAD_Deprem_Egitim_Rehberi_Sample.pdf").exists())
        self.assertTrue((REPO_ROOT / "data" / "afad-pdfs" / "AFAD_Yangin_Egitim_Rehberi_Sample.pdf").exists())

    def test_rag_chunks_populated(self) -> None:
        chunks_path = REPO_ROOT / "data" / "processed" / "afad_rag_chunks.jsonl"
        lines = [json.loads(x) for x in chunks_path.read_text(encoding="utf-8").splitlines() if x.strip()]
        scenarios = {c["scenario"] for c in lines}
        self.assertGreaterEqual(len(lines), 4)
        self.assertEqual(scenarios, {"earthquake", "fire"})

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
if __name__ == "__main__":
    unittest.main()
