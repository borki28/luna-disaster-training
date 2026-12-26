"""LUNA S20: Institutional Analytics — cohort KPIs, skill heatmaps, risk classification & CSV export."""

from __future__ import annotations

import csv
import io
import json
import sqlite3
import sys
from collections import Counter
from contextlib import closing
from pathlib import Path
from statistics import mean

REPO_ROOT = Path(__file__).resolve().parents[2]
DB_PATH = REPO_ROOT / ".local" / "training.sqlite"
EXPORTS_DIR = REPO_ROOT / "demo" / "exports"

if str(REPO_ROOT / "components" / "scoring_engine") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "components" / "scoring_engine"))
from dag_scorer import score_telemetry_session  # noqa: E402

from components.analytics.orchestrator import list_training_runs  # noqa: E402
from components.calibration_service.irt_elo import calibrate_trainee_proficiency  # noqa: E402
from components.persona_encoder.gmm_persona import PERSONA_ARCHETYPES, encode_behavioral_persona  # noqa: E402
from components.session_analysis import summarize  # noqa: E402

BRANCH_LABELS_TR = {
    "standard": "Standart Tahliye Yolu",
    "shelter_in_place_hot_door": "Sıcak Kapı → AFAD Oda İzolasyonu",
    "empty_extinguisher_evacuation": "Boş Yangın Tüpü → Hızlı Tahliye",
}


SKILL_LABELS_TR = {
    "eq_drop_cover_hold": "Deprem · Çök-Kapan-Tutun",
    "eq_hazard_check": "Deprem · Sigorta/Tehlike Kontrolü",
    "eq_safe_evacuation": "Deprem · Güvenli Tahliye",
    "fire_alarm_alert": "Yangın · Alarm & 112",
    "fire_pass_extinguisher": "Yangın · PASS Söndürücü",
    "fire_smoke_evacuation": "Yangın · Duman Altı Tahliye",
}


def _load_all_sessions(db_path: Path = DB_PATH, exports_dir: Path = EXPORTS_DIR) -> list[dict]:
    by_key: dict[tuple[str, str], dict] = {}

    if db_path.exists():
        try:
            with closing(sqlite3.connect(db_path)) as db:
                rows = db.execute("SELECT player, id, payload FROM sessions").fetchall()
                for player, sid, raw in rows:
                    session = json.loads(raw)
                    if isinstance(session, dict):
                        by_key[(str(player), str(sid))] = session
        except (sqlite3.Error, ValueError):
            pass

    if exports_dir.exists():
        for path in sorted(exports_dir.glob("*.json")):
            try:
                session = json.loads(path.read_text(encoding="utf-8"))
                if isinstance(session, dict) and session.get("user_id") and session.get("session_id"):
                    by_key.setdefault((str(session["user_id"]), str(session["session_id"])), session)
            except (ValueError, OSError):
                continue

    return list(by_key.values())


def build_institutional_analytics(
    db_path: Path = DB_PATH,
    exports_dir: Path = EXPORTS_DIR,
) -> dict:
    """Aggregate all stored LUNA training sessions into S20 Institutional Analytics KPIs."""
    sessions = _load_all_sessions(db_path=db_path, exports_dir=exports_dir)

    all_scores: list[float] = []
    scenario_scores: dict[str, list[float]] = {"earthquake": [], "fire": []}
    reactions: list[float] = []
    gate_passes = 0

    skill_correct: Counter[str] = Counter()
    skill_total: Counter[str] = Counter()
    missing_counter: Counter[str] = Counter()
    critical_counter: Counter[str] = Counter()
    persona_counts: Counter[str] = Counter()
    branch_totals: Counter[str] = Counter()
    branch_passes: Counter[str] = Counter()

    per_student: dict[str, dict] = {}

    for session in sessions:
        try:
            report = score_telemetry_session(session)
            metrics = summarize(session)
        except (KeyError, TypeError, ValueError):
            continue

        uid = str(report.get("user_id") or session.get("user_id") or "unknown")
        sc = report["scenario"]
        score = float(report["final_score"])
        gate_ok = bool(report["critical_error_gate_passed"])

        samples = session.get("pose_samples") or []
        speeds = [
            float(p.get("speed_mps", 0.0)) for p in samples if isinstance(p, dict) and p.get("speed_mps") is not None
        ]
        mean_speed = mean(speeds) if speeds else 1.4
        persona = encode_behavioral_persona(
            mean_speed_mps=mean_speed,
            hesitation_sec=float(metrics.get("hesitation_sec") or 2.0),
            panic_index=float(metrics.get("panic_jitter_index") or 0.0),
            hazard_exposure=min(1.0, float(metrics.get("hazard_exposure_sec") or 0.0) / 8.0),
            error_count=int(report.get("penalized_error_count", 0)),
        )
        dom_persona = persona["dominant_persona"]
        persona_counts[dom_persona] += 1

        branch_path = str(report.get("branch_path") or "standard")
        if branch_path not in BRANCH_LABELS_TR:
            branch_path = "standard"
        branch_totals[branch_path] += 1
        if gate_ok and score >= 80.0:
            branch_passes[branch_path] += 1

        all_scores.append(score)
        if sc in scenario_scores:
            scenario_scores[sc].append(score)
        if gate_ok:
            gate_passes += 1
        if metrics.get("first_action_sec") is not None:
            reactions.append(float(metrics["first_action_sec"]))

        for obs in report.get("skill_observations", []):
            sk = obs["skill_id"]
            skill_total[sk] += 1
            if obs["correct"] == 1:
                skill_correct[sk] += 1

        for act in report.get("missing_actions", []):
            missing_counter[act] += 1
        for err in report.get("critical_errors", []):
            critical_counter[err] += 1

        st = per_student.setdefault(
            uid,
            {
                "user_id": uid,
                "sessions": 0,
                "scores": [],
                "critical_errors": 0,
                "gate_failures": 0,
                "scenarios": set(),
                "history": [],
                "personas": Counter(),
            },
        )
        st["sessions"] += 1
        st["scores"].append(score)
        st["critical_errors"] += int(report.get("penalized_error_count", 0))
        if not gate_ok:
            st["gate_failures"] += 1
        st["scenarios"].add(sc)
        st["history"].append((report, metrics))
        st["personas"][dom_persona] += 1

    student_rows: list[dict] = []
    for st in per_student.values():
        avg_s = round(mean(st["scores"]), 1)
        if st["gate_failures"] > 0 or avg_s < 60:
            risk = "Yüksek Risk"
        elif avg_s < 82 or st["critical_errors"] > 0:
            risk = "Orta Risk"
        else:
            risk = "Düşük Risk"
        cal = calibrate_trainee_proficiency(st["history"])
        top_p = st["personas"].most_common(1)[0][0] if st["personas"] else "thorough"
        student_rows.append(
            {
                "user_id": st["user_id"],
                "session_count": st["sessions"],
                "avg_score": avg_s,
                "critical_errors": st["critical_errors"],
                "scenarios_covered": sorted(st["scenarios"]),
                "risk_level": risk,
                "theta_earthquake": cal["theta_by_scenario"]["earthquake"],
                "theta_fire": cal["theta_by_scenario"]["fire"],
                "global_theta": cal["global_theta"],
                "dominant_persona": top_p,
                "dominant_persona_tr": PERSONA_ARCHETYPES[top_p]["label_tr"],
            }
        )
    student_rows.sort(key=lambda r: (r["avg_score"], -r["critical_errors"]))

    skill_breakdown = []
    for sk, label in SKILL_LABELS_TR.items():
        tot = skill_total.get(sk, 0)
        rate = round(skill_correct.get(sk, 0) / tot, 4) if tot else None
        skill_breakdown.append(
            {
                "skill_id": sk,
                "label": label,
                "observations": tot,
                "pass_rate": rate,
            }
        )

    observed_skills = [s for s in skill_breakdown if s["pass_rate"] is not None]
    weakest_skill = min(observed_skills, key=lambda s: s["pass_rate"]) if observed_skills else None

    total_sessions = len(all_scores)
    persona_distribution = [
        {
            "persona_id": key,
            "label_tr": spec["label_tr"],
            "count": persona_counts.get(key, 0),
            "share": round(persona_counts.get(key, 0) / total_sessions, 4) if total_sessions else 0.0,
        }
        for key, spec in PERSONA_ARCHETYPES.items()
    ]
    branching_crisis_stats = [
        {
            "branch_id": key,
            "label_tr": label,
            "sessions": branch_totals.get(key, 0),
            "passes": branch_passes.get(key, 0),
            "pass_rate": round(branch_passes.get(key, 0) / branch_totals[key], 4)
            if branch_totals.get(key, 0)
            else None,
        }
        for key, label in BRANCH_LABELS_TR.items()
    ]
    mean_global_theta = round(mean(r["global_theta"] for r in student_rows), 3) if student_rows else 0.0

    return {
        "component": "S20 Institutional Analytics",
        "kpis": {
            "total_students": len(student_rows),
            "total_sessions": total_sessions,
            "mean_score": round(mean(all_scores), 1) if all_scores else 0.0,
            "earthquake_mean_score": round(mean(scenario_scores["earthquake"]), 1)
            if scenario_scores["earthquake"]
            else None,
            "fire_mean_score": round(mean(scenario_scores["fire"]), 1) if scenario_scores["fire"] else None,
            "critical_gate_pass_rate": round(gate_passes / total_sessions, 4) if total_sessions else 1.0,
            "mean_first_action_sec": round(mean(reactions), 1) if reactions else None,
            "mean_global_theta": mean_global_theta,
        },
        "weakest_skill": weakest_skill,
        "skill_breakdown": skill_breakdown,
        "persona_distribution_s6": persona_distribution,
        "branching_crisis_stats": branching_crisis_stats,
        "irt_theta_s5": [
            {
                "user_id": r["user_id"],
                "global_theta": r["global_theta"],
                "theta_earthquake": r["theta_earthquake"],
                "theta_fire": r["theta_fire"],
            }
            for r in student_rows
        ],
        "top_missing_actions": [{"action_id": k, "count": v} for k, v in missing_counter.most_common(5)],
        "top_critical_errors": [{"detail": k, "count": v} for k, v in critical_counter.most_common(5)],
        "students": student_rows,
        "recent_training_runs": list_training_runs()[:5],
    }


def export_students_csv(db_path: Path = DB_PATH, exports_dir: Path = EXPORTS_DIR) -> str:
    """Render institutional per-student analytics as UTF-8 CSV for educators."""
    analytics = build_institutional_analytics(db_path=db_path, exports_dir=exports_dir)
    buf = io.StringIO()
    writer = csv.DictWriter(
        buf,
        fieldnames=[
            "user_id",
            "session_count",
            "avg_score",
            "critical_errors",
            "scenarios_covered",
            "risk_level",
            "global_theta",
            "dominant_persona_tr",
        ],
        extrasaction="ignore",
    )
    writer.writeheader()
    for row in analytics["students"]:
        writer.writerow(
            {
                **row,
                "scenarios_covered": "|".join(row["scenarios_covered"]),
            }
        )
    return buf.getvalue()
