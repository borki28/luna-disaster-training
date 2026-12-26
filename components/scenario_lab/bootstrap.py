"""LUNA S18: Synthetic Bootstrap — cold-start cohort generator & BKT pre-training verifier."""

from __future__ import annotations

import sys
from pathlib import Path
from statistics import mean

from components.scenario_lab.compiler import compile_scenario
from components.scenario_lab.player_agent import PERSONAS, simulate_player_session
from components.scoring_engine.dag_scorer import score_telemetry_session

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT / "components" / "mastery_tracker") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "components" / "mastery_tracker"))
from bkt_model import BKTMasteryTracker  # noqa: E402


def run_synthetic_bootstrap(
    students_per_persona: int = 4,
    difficulty: str = "standard",
    seed_offset: int = 1000,
) -> dict:
    """Generate a multi-persona synthetic training cohort and evaluate BKT cold-start fit."""
    students_per_persona = max(1, min(15, int(students_per_persona)))
    specs = {
        "earthquake": compile_scenario("earthquake", difficulty=difficulty),
        "fire": compile_scenario("fire", difficulty=difficulty),
    }

    sessions_summary: list[dict] = []
    kt_rows = []
    scores_by_persona: dict[str, list[float]] = {p: [] for p in PERSONAS}
    critical_fail_count = 0

    seq = 0
    for persona in PERSONAS:
        for idx in range(students_per_persona):
            uid = f"synth_{persona}_{idx + 1}"
            for sc in ("earthquake", "fire"):
                seq += 1
                session = simulate_player_session(specs[sc], persona=persona, user_id=uid, seed=seed_offset + seq)
                report = score_telemetry_session(session)
                scores_by_persona[persona].append(report["final_score"])
                if not report["critical_error_gate_passed"]:
                    critical_fail_count += 1
                sessions_summary.append(
                    {
                        "session_id": session["session_id"],
                        "user_id": uid,
                        "persona": persona,
                        "scenario": sc,
                        "final_score": report["final_score"],
                        "critical_gate_passed": report["critical_error_gate_passed"],
                    }
                )
                for obs in report["skill_observations"]:
                    kt_rows.append(
                        {
                            "user_id": uid,
                            "skill_id": obs["skill_id"],
                            "correct": obs["correct"],
                        }
                    )

    bkt_metrics = {}
    avg_mastery = {}
    if kt_rows:
        tracker = BKTMasteryTracker().fit(kt_rows)
        bkt_metrics, avg_mastery = tracker.evaluate(kt_rows)

    total_sessions = len(sessions_summary)
    return {
        "component": "S18 Synthetic Bootstrap",
        "difficulty": difficulty,
        "total_students": students_per_persona * len(PERSONAS),
        "total_sessions": total_sessions,
        "total_skill_observations": len(kt_rows),
        "mean_score_overall": round(mean(s["final_score"] for s in sessions_summary), 2) if sessions_summary else 0.0,
        "mean_score_by_persona": {p: round(mean(vals), 2) for p, vals in scores_by_persona.items() if vals},
        "critical_gate_pass_rate": round(1.0 - critical_fail_count / max(total_sessions, 1), 4),
        "bkt_bootstrap_metrics": bkt_metrics,
        "bkt_avg_mastery": avg_mastery,
    }
