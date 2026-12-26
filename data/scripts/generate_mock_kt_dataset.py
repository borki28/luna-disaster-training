"""Generate an EdNet-KT1 / ASSISTments-compatible mock interaction dataset.

Used by Student 4 (Mastery Tracker & Calibration Service) for rapid baseline
implementation and unit testing before downloading full Kaggle datasets.
"""

import csv
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT_CSV = ROOT / "samples" / "mock_kt_interactions.csv"

SKILLS = [
    ("eq_drop_cover_hold", "earthquake", -0.4),
    ("eq_hazard_check", "earthquake", 0.3),
    ("eq_safe_evacuation", "earthquake", -0.1),
    ("fire_alarm_alert", "fire", -0.6),
    ("fire_pass_extinguisher", "fire", 0.5),
    ("fire_smoke_evacuation", "fire", 0.1),
]


def generate_mock_kt_csv(
    num_students: int = 60,
    steps_per_skill: int = 5,
    seed: int = 42,
    out_path: Path = OUT_CSV,
) -> Path:
    rng = np.random.default_rng(seed)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    rows = []
    timestamp = 1_734_500_000
    for s_idx in range(num_students):
        user_id = f"u_{s_idx + 1:03d}"
        theta = float(rng.normal(0.0, 1.0))  # latent IRT ability

        for skill_id, scenario, base_diff in SKILLS:
            learned = bool(rng.random() < 1.0 / (1.0 + math.exp(-(theta - base_diff))))
            for attempt in range(1, steps_per_skill + 1):
                item_id = f"{skill_id}_q{attempt}"
                item_diff = round(base_diff + (attempt - 3) * 0.15, 2)
                p_correct = 0.88 if learned else 0.22
                correct = int(rng.random() < p_correct)
                response_ms = int(rng.normal(4200 if correct else 7500, 900))
                response_ms = max(800, response_ms)
                rows.append(
                    {
                        "user_id": user_id,
                        "timestamp": timestamp,
                        "item_id": item_id,
                        "skill_id": skill_id,
                        "scenario": scenario,
                        "item_difficulty": item_diff,
                        "correct": correct,
                        "elapsed_ms": response_ms,
                    }
                )
                timestamp += 15
                if not learned and rng.random() < 0.32:
                    learned = True

    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    return out_path


if __name__ == "__main__":
    path = generate_mock_kt_csv()
    print(f"Generated mock KT interactions: {path}")
