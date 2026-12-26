"""Train and evaluate the BKT Mastery Tracker baseline on mock KT data."""

import csv
import json
from pathlib import Path

from bkt_model import BKTMasteryTracker

REPO_ROOT = Path(__file__).resolve().parents[2]
MOCK_CSV = REPO_ROOT / "data" / "samples" / "mock_kt_interactions.csv"
OUT_JSON = Path(__file__).resolve().parent / "baseline_metrics.json"


def main() -> None:
    with MOCK_CSV.open("r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    users = sorted({r["user_id"] for r in rows})
    split_idx = int(len(users) * 0.8)
    train_users = set(users[:split_idx])

    train_rows = [r for r in rows if r["user_id"] in train_users]
    test_rows = [r for r in rows if r["user_id"] not in train_users]

    tracker = BKTMasteryTracker().fit(train_rows)
    metrics, avg_mastery = tracker.evaluate(test_rows)

    result = {
        "model": "BKT-Baseline (Component 4: Mastery Tracker)",
        "dataset": str(MOCK_CSV.relative_to(REPO_ROOT)),
        "train_users": len(train_users),
        "test_users": len(users) - len(train_users),
        "test_metrics": metrics,
        "test_avg_final_mastery_by_skill": avg_mastery,
    }
    OUT_JSON.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
