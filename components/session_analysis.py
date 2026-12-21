"""Extract metrics from either a browser or Unity telemetry session."""

from math import hypot
from statistics import mean


def summarize(session):
    samples = session.get("pose_samples", [])
    distance = sum(
        hypot(b["x"] - a["x"], b["z"] - a["z"])
        for a, b in zip(samples, samples[1:])
    )
    first_action = min(
        (event["t_sec"] for event in session["events"]
         if event["action_id"] not in {"SIM_START", "SHAKING_STOPPED", "SIM_END"}),
        default=None,
    )
    return {
        "crouch_fraction": round(mean(p["is_crouching"] for p in samples), 3) if samples else None,
        "moving_fraction": round(mean(p["speed_mps"] > 0.1 for p in samples), 3) if samples else None,
        "duration_sec": session["duration_sec"],
        "distance_m": round(distance, 1) if len(samples) >= 2 else None,
        "first_action_sec": first_action,
        "sample_count": len(samples),
    }


def learning_plan(history, mastery):
    """Baseline Elo and observed skill gaps. Only count completed evacuations."""
    from components.scoring_engine.dag_scorer import SKILL_ACTIONS

    ratings = {"earthquake": 1000.0, "fire": 1000.0}
    attempts = dict.fromkeys(ratings, 0)
    errors = 0
    reactions = []
    for report, features in history:
        scenario = report["scenario"]
        expected = 1 / (1 + 10 ** ((1000 - ratings[scenario]) / 400))
        outcome = report["final_score"] / 100 if report["critical_error_gate_passed"] else 0
        ratings[scenario] += 32 * (outcome - expected)
        attempts[scenario] += 1
        errors += report["penalized_error_count"]
        if features["first_action_sec"] is not None:
            reactions.append(features["first_action_sec"])

    gaps = []
    for scenario, skills in SKILL_ACTIONS.items():
        for skill, actions in skills.items():
            if mastery["observations_by_skill"].get(skill, 0):
                value = mastery["mastery_by_skill"][skill]
                gaps.append({"skill": skill, "scenario": scenario, "action": actions[0], "mastery": value})
    gaps.sort(key=lambda gap: gap["mastery"])
    focus = next((gap for gap in gaps if gap["mastery"] < 0.75), None)
    next_scenario = min(ratings, key=lambda key: (attempts[key], ratings[key]))
    if focus:
        next_scenario = focus["scenario"]
    mode = "standard"
    if history and (errors / len(history) >= 1 or ratings[next_scenario] < 990):
        mode = "guided"
    elif attempts[next_scenario] >= 2 and ratings[next_scenario] >= 1020:
        mode = "independent"
    return {
        "completed": len(history),
        "ratings": {key: round(value) for key, value in ratings.items()},
        "attempts": attempts,
        "focus": focus,
        "next_scenario": next_scenario,
        "profile": mode,
        "hint_delay": {"guided": 3, "standard": 6, "independent": 10}[mode],
        "mean_first_action_sec": round(mean(reactions), 1) if reactions else None,
    }
