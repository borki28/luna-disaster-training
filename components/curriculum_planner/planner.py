"""LUNA Service S8: Prerequisite-Gated Flow + Contextual UCB Curriculum Planner.

Implements Equations (1) & (2) synthesized in LUNA S8 SLR (Shabana et al.,
CurriculumTutor 2022; Rzepka et al., GoFlow 2023; Rafiee et al., 2024):

    v* = argmax_{v in V_eligible} [ mu_hat_{u,v}
                                    + c * sqrt(ln(N_u + 1) / (n_{u,v} + 1))
                                    + alpha * Weak(v, w_u)
                                    - beta * |b_v - theta_u| ]

Integrates S4 mastery + forgetting, S5 2PL-IRT theta_u, and S7 graph-propagated
weaknesses to select the optimal real-life disaster scenario in the learner's
Flow channel with a transparent Explainable AI (XAI) rationale.
"""

from __future__ import annotations

import math

from components.calibration_service.irt_elo import irt_2pl_probability
from components.scenario_lab.compiler import REAL_SCENARIOS_JSON, _load_real_scenarios, compile_real_case_scenario
from components.weakness_predictor.predictor import predict_scenario_failure_risk, predict_skill_weaknesses

ACTION_TO_SKILL = {
    "MOVE_AWAY_FROM_WINDOW": "eq_drop_cover_hold",
    "DROP_COVER_HOLD": "eq_drop_cover_hold",
    "CHECK_HAZARDS": "eq_hazard_check",
    "GRAB_EMERGENCY_BAG": "eq_hazard_check",
    "EVACUATE_EXIT": "eq_safe_evacuation",
    "TRIGGER_FIRE_ALARM": "fire_alarm_alert",
    "USE_EXTINGUISHER": "fire_pass_extinguisher",
    "CROUCH_BELOW_SMOKE": "fire_smoke_evacuation",
    "CHECK_DOOR_TEMP": "fire_smoke_evacuation",
}


def _case_skills(case: dict) -> list[str]:
    sc = case.get("scenario", "earthquake")
    skills = set()
    for act in case.get("dag_actions_observed", []):
        sk = ACTION_TO_SKILL.get(act)
        if sk:
            if act == "EVACUATE_EXIT" and sc == "fire":
                sk = "fire_smoke_evacuation"
            skills.add(sk)
    if not skills:
        skills.add("eq_drop_cover_hold" if sc == "earthquake" else "fire_smoke_evacuation")
    return sorted(skills)


def _estimate_case_beta(compiled_spec: dict) -> tuple[float, int]:
    """Estimate IRT item difficulty b_v in [-1.0, +1.5] from compiled 3D physics & twists."""
    diff_base = {"beginner": -0.5, "standard": 0.15, "advanced": 0.85}.get(
        compiled_spec.get("difficulty", "standard"), 0.15
    )
    twists = compiled_spec.get("variation_3d", {}).get("crisisTwists", {})
    twist_cnt = sum(1 for v in twists.values() if v)
    blackout = 0.25 if compiled_spec.get("real_case", {}).get("blackout_risk") else 0.0
    beta = round(min(1.5, diff_base + 0.25 * twist_cnt + blackout), 3)
    return beta, twist_cnt


def plan_adaptive_curriculum(
    *,
    mastery_by_skill: dict,
    theta_by_scenario: dict,
    forgetting_risk_by_skill: dict | None = None,
    persona_posteriors: dict | None = None,
    completed_case_counts: dict | None = None,
    total_sessions: int = 0,
    scenario_filter: str | None = None,
) -> dict:
    """Rank eligible real-life disaster cases using S8 Contextual UCB + Flow Alignment."""
    cases = _load_real_scenarios(REAL_SCENARIOS_JSON)
    if scenario_filter in ("earthquake", "fire"):
        cases = [c for c in cases if c.get("scenario") == scenario_filter]
    if not cases:
        raise ValueError("No candidate scenarios available for S8 curriculum planning")

    weak_report = predict_skill_weaknesses(
        mastery_by_skill,
        forgetting_risk_by_skill=forgetting_risk_by_skill,
        persona_posteriors=persona_posteriors,
    )
    weak_map = weak_report["weakness_by_skill"]
    counts = completed_case_counts or {}

    c_ucb, alpha_w, beta_flow = 0.35, 0.95, 0.45
    ranked: list[dict] = []
    for case in cases:
        sid = case["scenario_id"]
        compiled = compile_real_case_scenario(sid)
        sc = compiled["scenario"]
        theta_u = float(theta_by_scenario.get(sc, 0.0))
        b_v, twist_cnt = _estimate_case_beta(compiled)
        skills = _case_skills(case)

        fail_risk = predict_scenario_failure_risk(
            scenario_beta=b_v,
            target_skills=skills,
            weakness_by_skill=weak_map,
            theta_u=theta_u,
            crisis_twist_count=twist_cnt,
        )
        weak_score = sum(weak_map.get(s, 0.5) for s in skills) / len(skills)
        n_uv = int(counts.get(sid, 0))
        ucb_explore = c_ucb * math.sqrt(math.log(max(2, total_sessions + 2)) / (n_uv + 1.0))
        flow_gap = abs(b_v - theta_u)
        irt_prob = irt_2pl_probability(theta_u, b_v, alpha=1.25)

        # S8 SLR Equation (2): Contextual UCB + Weakness Remediation + Flow Alignment
        mu_hat = 1.0 - abs(irt_prob - 0.65)  # optimal ZPD success zone ~65%
        ucb_score = mu_hat + ucb_explore + alpha_w * weak_score - beta_flow * flow_gap

        ranked.append(
            {
                "scenario_id": sid,
                "scenario": sc,
                "title": case["title"],
                "event_name": case["event_name"],
                "target_skills": skills,
                "item_beta": b_v,
                "theta_u": theta_u,
                "irt_success_prob": round(irt_prob, 3),
                "predicted_failure_risk": fail_risk,
                "weakness_score": round(weak_score, 3),
                "flow_gap": round(flow_gap, 3),
                "ucb_score": round(ucb_score, 4),
                "compiled_spec": compiled,
            }
        )

    ranked.sort(key=lambda r: r["ucb_score"], reverse=True)
    best = ranked[0]
    rationale_tr = (
        f"S8 Akış+UCB seçimi: '{best['event_name']}' "
        f"(Hedef beceri: {', '.join(best['target_skills'])}, "
        f"2PL-IRT başarı tahmini %{int(best['irt_success_prob'] * 100)}, "
        f"S7 zayıflık skoru {best['weakness_score']:.2f}, akış farkı {best['flow_gap']:.2f})."
    )

    return {
        "component": "S8 Curriculum Planner (Contextual UCB + Flow + 2PL-IRT)",
        "recommended": {k: v for k, v in best.items() if k != "compiled_spec"},
        "compiled_spec": best["compiled_spec"],
        "weakness_summary": weak_report,
        "rationale_tr": rationale_tr,
        "top_3_candidates": [{k: v for k, v in item.items() if k != "compiled_spec"} for item in ranked[:3]],
    }
