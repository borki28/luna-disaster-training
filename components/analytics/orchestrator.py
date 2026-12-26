"""LUNA S19: Training Orchestrator — multi-dataset BKT training, evaluation & run registry."""

from __future__ import annotations

import csv
import json
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SAMPLES_DIR = REPO_ROOT / "data" / "samples"
RUNS_FILE = REPO_ROOT / ".local" / "model_runs.json"

if str(REPO_ROOT / "components" / "mastery_tracker") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "components" / "mastery_tracker"))
from bkt_model import BKTMasteryTracker  # noqa: E402

from components.scenario_lab.bootstrap import run_synthetic_bootstrap  # noqa: E402


def _eval_csv_dataset(name: str, csv_path: Path, max_rows: int = 800) -> dict | None:
    if not csv_path.exists():
        return None
    with csv_path.open("r", encoding="utf-8") as f:
        rows = []
        for idx, row in enumerate(csv.DictReader(f)):
            if idx >= max_rows:
                break
            rows.append(row)
    if not rows:
        return None

    users = sorted({r["user_id"] for r in rows})
    split = max(1, int(len(users) * 0.8))
    train_u = set(users[:split])
    train_rows = [r for r in rows if r["user_id"] in train_u]
    test_rows = [r for r in rows if r["user_id"] not in train_u] or train_rows

    t0 = time.perf_counter()
    tracker = BKTMasteryTracker().fit(train_rows)
    metrics, _ = tracker.evaluate(test_rows)
    elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)

    return {
        "dataset": name,
        "source_file": csv_path.name,
        "train_users": len(train_u),
        "test_users": len(users) - len(train_u) if len(users) > 1 else 1,
        "num_skills": len(tracker.skill_params),
        "metrics": metrics,
        "duration_ms": elapsed_ms,
    }


def list_training_runs(runs_file: Path = RUNS_FILE) -> list[dict]:
    if not runs_file.exists():
        return []
    try:
        data = json.loads(runs_file.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except (ValueError, OSError):
        return []


def run_training_pipeline(
    include_external: bool = True,
    students_per_persona: int = 3,
    runs_file: Path = RUNS_FILE,
) -> dict:
    """Execute S19 multi-dataset BKT training & benchmark orchestration."""
    t0 = time.perf_counter()
    benchmarks: list[dict] = []

    luna_mock = _eval_csv_dataset("LUNA Disaster Mock KT", SAMPLES_DIR / "mock_kt_interactions.csv", max_rows=2000)
    if luna_mock:
        benchmarks.append(luna_mock)

    if include_external:
        for label, fname in (
            ("EdNet-KT1 (Kaggle)", "ednet_kt1_sample.csv"),
            ("ASSISTments 2012 (Kaggle)", "assistments_2012_sample.csv"),
        ):
            res = _eval_csv_dataset(label, SAMPLES_DIR / fname, max_rows=600)
            if res:
                benchmarks.append(res)

    boot = run_synthetic_bootstrap(students_per_persona=students_per_persona, difficulty="standard")
    benchmarks.append(
        {
            "dataset": "S18 Synthetic AI Cohort",
            "source_file": "generated_in_memory",
            "train_users": boot["total_students"],
            "test_users": boot["total_students"],
            "num_skills": len(boot.get("bkt_avg_mastery", {})),
            "metrics": boot.get("bkt_bootstrap_metrics", {}),
            "duration_ms": 0.0,
        }
    )

    run_record = {
        "component": "S19 Training Orchestrator",
        "run_id": f"train_{int(time.time())}",
        "completed_at_utc": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "total_duration_ms": round((time.perf_counter() - t0) * 1000, 1),
        "benchmarks": benchmarks,
    }

    runs_file.parent.mkdir(parents=True, exist_ok=True)
    history = list_training_runs(runs_file)
    history.insert(0, run_record)
    runs_file.write_text(json.dumps(history[:10], indent=2, ensure_ascii=False), encoding="utf-8")

    return run_record
