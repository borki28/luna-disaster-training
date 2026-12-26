"""LUNA Service S6: Typology-Anchored Soft-GMM Behavioral Persona Encoder.

Implements the stability-first Gaussian Mixture Model (GMM) soft-clustering
formulation synthesized in LUNA S6 SLR (Skalka et al., IEEE Access 2026;
Skalka & Valko, 2026; Huang et al., 2023):

    gamma_{u,k} = (pi_k * N(x_u | mu_k, Sigma_k)) / sum_j (pi_j * N(x_u | mu_j, Sigma_j))

Feature vector x_u in [0, 1]^4:
    [speed_norm, hesitation_norm, jitter_norm, exposure_norm]

Archetypes (K = 4):
    - thorough   : Soğukkanlı & Sistemli (steady pace, low jitter, low exposure)
    - hasty      : Aceleci / Riskli Hız (fast movement, low hesitation, moderate-high exposure)
    - hesitant   : Tereddütlü / Donan (low speed, high hesitation, moderate jitter)
    - risk_blind : Panik / Tehlike Körlüğü (erratic jitter, high hazard exposure)

Ethical Safeguard (S6 SLR Blueprint #4):
    Persona posteriors strictly govern assistive hint pacing (S9/S10) and
    scenario adaptation — never penalizing S3 certification scores.
"""

from __future__ import annotations

import math
from typing import Dict

PERSONA_ARCHETYPES: Dict[str, dict] = {
    "thorough": {
        "label_tr": "Soğukkanlı & Sistemli",
        "prior": 0.30,
        "mean": (0.48, 0.14, 0.14, 0.10),
        "var": (0.065, 0.045, 0.045, 0.045),
    },
    "hasty": {
        "label_tr": "Aceleci / Hızlı Risk Alan",
        "prior": 0.24,
        "mean": (0.86, 0.08, 0.36, 0.45),
        "var": (0.055, 0.040, 0.065, 0.075),
    },
    "hesitant": {
        "label_tr": "Tereddütlü / Donan",
        "prior": 0.26,
        "mean": (0.12, 0.82, 0.28, 0.36),
        "var": (0.045, 0.060, 0.065, 0.075),
    },
    "risk_blind": {
        "label_tr": "Panik / Tehlike Körlüğü",
        "prior": 0.20,
        "mean": (0.64, 0.32, 0.80, 0.84),
        "var": (0.080, 0.075, 0.060, 0.055),
    },
}


def _diag_gaussian_pdf(x: tuple[float, ...], mu: tuple[float, ...], var: tuple[float, ...]) -> float:
    log_p = 0.0
    for xi, mi, vi in zip(x, mu, var):
        v = max(1e-4, vi)
        log_p += -0.5 * (math.log(2.0 * math.pi * v) + ((xi - mi) ** 2) / v)
    return math.exp(max(-60.0, log_p))


def encode_behavioral_persona(
    *,
    mean_speed_mps: float,
    hesitation_sec: float,
    panic_index: float,
    hazard_exposure: float,
    error_count: int = 0,
) -> dict:
    """Compute soft GMM posterior persona vector pi_u and normalized uncertainty H(pi_u)."""
    speed_norm = max(0.0, min(1.0, mean_speed_mps / 3.4))
    hesitation_norm = max(0.0, min(1.0, hesitation_sec / 6.0))
    jitter_norm = max(0.0, min(1.0, panic_index))
    exposure_norm = max(0.0, min(1.0, hazard_exposure + min(0.35, error_count * 0.22)))
    x = (speed_norm, hesitation_norm, jitter_norm, exposure_norm)

    weighted = {}
    total = 0.0
    for key, spec in PERSONA_ARCHETYPES.items():
        val = spec["prior"] * _diag_gaussian_pdf(x, spec["mean"], spec["var"])
        weighted[key] = val
        total += val

    if total <= 1e-12:
        posteriors = {k: round(1.0 / len(PERSONA_ARCHETYPES), 4) for k in PERSONA_ARCHETYPES}
    else:
        posteriors = {k: round(v / total, 4) for k, v in weighted.items()}

    dominant = max(posteriors, key=posteriors.get)
    # Normalized Shannon entropy in [0, 1] (0 = core archetype, 1 = ambiguous boundary operator)
    entropy = 0.0
    for p in posteriors.values():
        if p > 1e-9:
            entropy -= p * math.log(p)
    uncertainty = round(min(1.0, entropy / math.log(len(PERSONA_ARCHETYPES))), 3)

    return {
        "component": "S6 Persona Encoder (Soft-GMM)",
        "dominant_persona": dominant,
        "dominant_label_tr": PERSONA_ARCHETYPES[dominant]["label_tr"],
        "posteriors": posteriors,
        "uncertainty": uncertainty,
        "is_boundary_operator": uncertainty >= 0.72,
        "feature_vector": {
            "speed_norm": round(speed_norm, 3),
            "hesitation_norm": round(hesitation_norm, 3),
            "jitter_norm": round(jitter_norm, 3),
            "exposure_norm": round(exposure_norm, 3),
        },
    }
