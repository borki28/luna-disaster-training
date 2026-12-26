"""LUNA Service S7: Side-Information Matrix Factorization + Prerequisite Graph Weakness Predictor.

Implements the side-information factorization & prerequisite knowledge-graph
formulation synthesized in LUNA S7 SLR (Wang et al., GNMF 2023; Li & Tang,
HKGEduRec 2025; Chen et al., KANOptiKT 2025):

    y_hat_{u,v} = sigmoid(mu + b_u + b_v + p_u^T q_v)

Combines S4 mastery + forgetting decay, S5 latent ability theta_u, S6 persona
side features, and prerequisite graph propagation to forecast failure risk on
both observed and cold-start disaster scenarios.
"""

from __future__ import annotations

import math
from typing import Dict

SKILL_PREREQUISITES: Dict[str, tuple[str, ...]] = {
    "eq_drop_cover_hold": (),
    "eq_hazard_check": ("eq_drop_cover_hold",),
    "eq_safe_evacuation": ("eq_drop_cover_hold", "eq_hazard_check"),
    "fire_alarm_alert": (),
    "fire_pass_extinguisher": ("fire_alarm_alert",),
    "fire_smoke_evacuation": ("fire_alarm_alert", "fire_pass_extinguisher"),
}


def _sigmoid(x: float) -> float:
    x = max(-20.0, min(20.0, x))
    return 1.0 / (1.0 + math.exp(-x))


def predict_skill_weaknesses(
    mastery_by_skill: dict,
    forgetting_risk_by_skill: dict | None = None,
    persona_posteriors: dict | None = None,
) -> dict:
    """Compute prerequisite-graph-propagated weakness scores w_u in [0, 1] per skill."""
    forgetting = forgetting_risk_by_skill or {}
    persona = persona_posteriors or {}
    hasty_bias = 0.08 * float(persona.get("hasty", 0.0)) + 0.10 * float(persona.get("risk_blind", 0.0))

    base_weak = {}
    for skill in SKILL_PREREQUISITES:
        m = float(mastery_by_skill.get(skill, 0.5))
        decay = float(forgetting.get(skill, 0.0))
        base_weak[skill] = max(0.0, min(1.0, (1.0 - m) + 0.85 * decay + hasty_bias))

    # Prerequisite Knowledge Graph message passing (1-hop topological propagation)
    propagated = {}
    for skill, parents in SKILL_PREREQUISITES.items():
        if not parents:
            propagated[skill] = round(base_weak[skill], 4)
        else:
            parent_mean = sum(base_weak[p] for p in parents) / len(parents)
            val = min(1.0, 0.78 * base_weak[skill] + 0.22 * parent_mean)
            propagated[skill] = round(val, 4)

    top_weakness = max(propagated, key=propagated.get)
    return {
        "component": "S7 Weakness Predictor (Graph-Reg MF)",
        "weakness_by_skill": propagated,
        "top_weakness_skill": top_weakness,
        "top_weakness_score": propagated[top_weakness],
    }


def predict_scenario_failure_risk(
    *,
    scenario_beta: float,
    target_skills: list[str],
    weakness_by_skill: dict,
    theta_u: float,
    crisis_twist_count: int = 0,
) -> float:
    """Biased side-information MF failure likelihood y_hat_{u,v} in [0, 1]."""
    mu = -0.35
    b_u = -0.55 * theta_u
    b_v = 0.70 * scenario_beta + 0.22 * crisis_twist_count
    # Inner product p_u^T q_v over active scenario skill tags
    if target_skills:
        skill_interaction = sum(float(weakness_by_skill.get(s, 0.5)) for s in target_skills) / len(target_skills)
    else:
        skill_interaction = 0.5
    logit = mu + b_u + b_v + 1.65 * (skill_interaction - 0.45)
    return round(_sigmoid(logit), 4)
