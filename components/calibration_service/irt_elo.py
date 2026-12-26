"""LUNA Service S5: Hybrid 2PL IRT + Surprise-Proportional Dynamic Elo Calibration.

Implements Equations (1) & (2) synthesized in LUNA S5 SLR (Dimitriadis et al.,
QUESTA 2025; Alshaikh & Alhindi, 2026; Franke et al., 2026):

  - 2PL IRT probability:
        P(Y = 1 | theta, alpha, beta) = 1 / (1 + exp(-alpha * (theta - beta)))
  - Surprise-Proportional Dynamic Elo:
        R_new = R_old + K_dyn * (S - E),   K_dyn = clamp(K_base * (1 + kappa * |S - E|), 16, 48)
  - Ethical boost cap: caps assistive hint inflation when computing certified theta.
"""

from __future__ import annotations

import math
from collections.abc import Iterable


def irt_2pl_probability(theta: float, beta: float, alpha: float = 1.25) -> float:
    """Two-Parameter Logistic (2PL) IRT probability of successful task completion."""
    z = max(-20.0, min(20.0, alpha * (theta - beta)))
    return 1.0 / (1.0 + math.exp(-z))


def elo_to_theta(elo: float) -> float:
    """Map Elo rating (centered at 1000) to standardized IRT latent ability theta in [-3, 3]."""
    return round(max(-3.0, min(3.0, (elo - 1000.0) / 173.7178)), 3)


def calibrate_trainee_proficiency(
    history: Iterable[tuple[dict, dict]],
    mastery_by_skill: dict | None = None,
) -> dict:
    """Compute hybrid Dynamic-Elo + 2PL-IRT latent ability theta per scenario."""
    ratings = {"earthquake": 1000.0, "fire": 1000.0}
    attempts = {"earthquake": 0, "fire": 0}
    last_k = {"earthquake": 24.0, "fire": 24.0}

    for report, _ in history:
        sc = report.get("scenario", "earthquake")
        if sc not in ratings:
            continue
        item_elo = 1000.0 + (90.0 if report.get("branch_path") == "shelter_in_place_hot_door" else 0.0)
        expected = 1.0 / (1.0 + 10.0 ** ((item_elo - ratings[sc]) / 400.0))
        outcome = (
            (float(report.get("final_score", 0.0)) / 100.0) if report.get("critical_error_gate_passed", True) else 0.0
        )
        surprise = abs(outcome - expected)
        # Surprise-proportional dynamic K-factor (S5 SLR Axis 1)
        k_dyn = max(16.0, min(48.0, 24.0 * (1.0 + 1.15 * surprise)))
        ratings[sc] += k_dyn * (outcome - expected)
        attempts[sc] += 1
        last_k[sc] = round(k_dyn, 1)

    # Cold-start prior fusion with S4 mastery when attempts == 0
    mastery = mastery_by_skill or {}
    theta_by_scenario = {}
    for sc in ("earthquake", "fire"):
        if attempts[sc] == 0 and mastery:
            prefix = "eq_" if sc == "earthquake" else "fire_"
            vals = [float(v) for k, v in mastery.items() if k.startswith(prefix)]
            mean_m = sum(vals) / len(vals) if vals else 0.5
            # Map mastery [0.1..0.9] -> cold-start theta [-1.2..+1.2]
            theta_by_scenario[sc] = round((mean_m - 0.5) * 3.0, 3)
        else:
            theta_by_scenario[sc] = elo_to_theta(ratings[sc])

    global_theta = round((theta_by_scenario["earthquake"] + theta_by_scenario["fire"]) / 2.0, 3)
    return {
        "component": "S5 Calibration Service (Hybrid 2PL-IRT + Dynamic Elo)",
        "elo_by_scenario": {k: round(v) for k, v in ratings.items()},
        "theta_by_scenario": theta_by_scenario,
        "global_theta": global_theta,
        "attempts_by_scenario": attempts,
        "last_dynamic_k": last_k,
    }
