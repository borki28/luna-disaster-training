"""LUNA Component 2: Scoring Engine (Directed Action Graph + Rule/Penalty Model).

Implements DAG-based action evaluation (Strada & Bottino 2021) combined with
dual-layer error & time penalties (Sparvoli & Quagliarini 2026) for Earthquake
and Fire telemetry sessions exported by Unity.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Dict, List, Set


@dataclass(frozen=True)
class ActionNode:
    action_id: str
    weight: float
    prerequisites: tuple[str, ...] = ()
    target_max_sec: float | None = None


SCENARIO_DAGS: Dict[str, List[ActionNode]] = {
    "earthquake": [
        ActionNode("MOVE_AWAY_FROM_WINDOW", weight=15.0, target_max_sec=8.0),
        ActionNode("DROP_COVER_HOLD", weight=30.0, target_max_sec=10.0),
        ActionNode("SHAKING_STOPPED", weight=10.0, prerequisites=("DROP_COVER_HOLD",)),
        ActionNode("CHECK_HAZARDS", weight=15.0, prerequisites=("SHAKING_STOPPED",)),
        ActionNode("GRAB_EMERGENCY_BAG", weight=10.0, prerequisites=("SHAKING_STOPPED",)),
        ActionNode("EVACUATE_EXIT", weight=20.0, prerequisites=("SHAKING_STOPPED",), target_max_sec=60.0),
    ],
    "fire": [
        ActionNode("TRIGGER_FIRE_ALARM", weight=20.0, target_max_sec=10.0),
        ActionNode("CROUCH_BELOW_SMOKE", weight=20.0, target_max_sec=15.0),
        ActionNode("USE_EXTINGUISHER", weight=20.0, prerequisites=("TRIGGER_FIRE_ALARM",)),
        ActionNode("CHECK_DOOR_TEMP", weight=15.0),
        ActionNode("EVACUATE_EXIT", weight=25.0, prerequisites=("CHECK_DOOR_TEMP",), target_max_sec=50.0),
    ],
}

CRITICAL_ERROR_LIMITS = {
    "earthquake": 2,
    "fire": 2,
}

# Branching AFAD-valid crisis equivalents:
# - Empty/faulty extinguisher recognized & bypassed -> satisfies USE_EXTINGUISHER
# - Hot exit door -> Shelter-in-Place (SEAL_DOOR_GAP + SIGNAL_AT_WINDOW) satisfies EVACUATE_EXIT
BRANCH_EQUIVALENTS = {
    "fire": {
        "USE_EXTINGUISHER": (("EXTINGUISHER_EMPTY_BYPASS",),),
        "EVACUATE_EXIT": (("SEAL_DOOR_GAP", "SIGNAL_AT_WINDOW"),),
    },
    "earthquake": {},
}
SKILL_ACTIONS = {
    "earthquake": {
        "eq_drop_cover_hold": ("DROP_COVER_HOLD",),
        "eq_hazard_check": ("CHECK_HAZARDS",),
        "eq_safe_evacuation": ("EVACUATE_EXIT",),
    },
    "fire": {
        "fire_alarm_alert": ("TRIGGER_FIRE_ALARM",),
        "fire_pass_extinguisher": ("USE_EXTINGUISHER",),
        "fire_smoke_evacuation": (
            "CROUCH_BELOW_SMOKE",
            "EVACUATE_EXIT"
        ),
    },
}


def build_skill_observations(
    scenario, first_seen_time, error_events
):
    outcomes = {}
    error_actions = {
        ev["action_id"] for ev in error_events
    }

    for node in SCENARIO_DAGS[scenario]:
        aid = node.action_id

        if aid == "SHAKING_STOPPED":
            continue

        if aid in error_actions:
            outcomes[aid] = False

        elif aid in first_seen_time:
            outcomes[aid] = all(
                p in first_seen_time
                and first_seen_time[p] <= first_seen_time[aid]
                for p in node.prerequisites
            )

        else:
            outcomes[aid] = None

    observations = []

    for skill, actions in SKILL_ACTIONS[scenario].items():
        values = [outcomes.get(a) for a in actions]

        if False in values:
            correct = 0
        elif all(v is True for v in values):
            correct = 1
        else:
            continue

        observations.append({
            "skill_id": skill,
            "correct": correct,
            "source_actions": list(actions)
        })

    return observations
def score_telemetry_session(session: dict, rag_chunks_path: Path | None = None) -> dict:
    scenario = session["scenario"]
    if scenario not in SCENARIO_DAGS:
        raise ValueError(f"Unsupported scenario: {scenario}")

    dag = SCENARIO_DAGS[scenario]
    events = sorted(session.get("events", []), key=lambda e: float(e["t_sec"]))

    first_seen_time: Dict[str, float] = {}
    error_events: List[dict] = []
    for ev in events:
        aid = ev["action_id"]
        if ev.get("is_error", False):
            error_events.append(ev)
        elif aid not in first_seen_time:
            first_seen_time[aid] = float(ev["t_sec"])

    # Resolve AFAD-valid branching crisis paths (e.g., Hot-Door Shelter-in-Place, Empty Extinguisher Bypass)
    branch_path = "standard_evacuation"
    effective_seen = dict(first_seen_time)
    for target_action, alt_groups in BRANCH_EQUIVALENTS.get(scenario, {}).items():
        if target_action in effective_seen:
            continue
        for group in alt_groups:
            if all(act in first_seen_time for act in group):
                effective_seen[target_action] = max(first_seen_time[act] for act in group)
                if "SIGNAL_AT_WINDOW" in group:
                    branch_path = "shelter_in_place_hot_door"
                elif "EXTINGUISHER_EMPTY_BYPASS" in group and branch_path == "standard_evacuation":
                    branch_path = "empty_extinguisher_evacuation"
                break

    completed: Set[str] = set()
    missing_steps: List[str] = []
    order_violations: List[str] = []
    time_penalties: List[str] = []

    raw_score = 0.0
    penalty_total = 0.0

    for node in dag:
        if node.action_id == "SHAKING_STOPPED":
            if node.action_id in effective_seen:
                completed.add(node.action_id)
            continue

        if node.action_id not in effective_seen:
            missing_steps.append(node.action_id)
            continue

        t_act = effective_seen[node.action_id]
        prereq_ok = all(
            (p in effective_seen and effective_seen[p] <= t_act)
            for p in node.prerequisites
        )

        if prereq_ok:
            raw_score += node.weight
        else:
            raw_score += node.weight * 0.5
            order_violations.append(
                f"{node.action_id} performed before prerequisites {list(node.prerequisites)}"
            )

        if node.target_max_sec is not None and t_act > node.target_max_sec:
            overtime_pen = min(5.0, round((t_act - node.target_max_sec) * 0.5, 2))
            penalty_total += overtime_pen
            time_penalties.append(
                f"{node.action_id} delayed ({t_act:.1f}s > {node.target_max_sec:.1f}s, -{overtime_pen})"
            )
        completed.add(node.action_id)
    max_user_score = sum(
        node.weight for node in dag
        if node.action_id != "SHAKING_STOPPED"
    )

    raw_score = (
        raw_score * 100.0 / max_user_score
        if max_user_score else 0.0
    )
    # Group likely repeated critical-error input events.
    independent_error_events = []
    previous_error = None

    for ev in events:
        if not ev.get("is_error", False):
            previous_error = None
            continue

        signature = tuple(
            ev.get(key) for key in
            ("action_id", "zone", "target_object", "details")
        )
        event_time = float(ev["t_sec"])

        if (
            previous_error is None
            or signature != previous_error[0]
            or event_time - previous_error[1] > 0.75
        ):
            independent_error_events.append(ev)

        previous_error = (signature, event_time)

    error_penalty = len(independent_error_events) * 25.0
    penalty_total += error_penalty
    critical_error_limit = CRITICAL_ERROR_LIMITS[scenario]

    critical_gate_passed = (
        len(independent_error_events) < critical_error_limit
    )
    final_score = round(max(0.0, min(100.0, raw_score - penalty_total)), 2)

    # Optional RAG grounding reference for Debrief Agent
    rag_references: List[dict] = []
    if rag_chunks_path and rag_chunks_path.exists():
        for line in rag_chunks_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            chunk = json.loads(line)
            if chunk.get("scenario") == scenario:
                rag_references.append({"chunk_id": chunk["chunk_id"], "section": chunk["section"]})

    return {
        "session_id": session.get("session_id"),
        "user_id": session.get("user_id"),
        "scenario": scenario,
        "final_score": final_score,
        "raw_dag_score": round(raw_score, 2),
        "total_penalty": round(penalty_total, 2),
        "completed_actions": sorted(completed),
        "missing_actions": missing_steps,
        "order_violations": order_violations,
        "time_penalties": time_penalties,
        "critical_errors": [e.get("details", e["action_id"]) for e in error_events],
        "penalized_error_count": len(independent_error_events),
        "suppressed_repeat_count": len(error_events) - len(independent_error_events),
        "critical_error_limit": critical_error_limit,
        "critical_error_gate_passed": critical_gate_passed,
        "branch_path": branch_path,
        "positive_reflexes": [
            aid for aid in ("AFTERSHOCK_PROTECTED", "SEAL_DOOR_GAP", "SIGNAL_AT_WINDOW", "EXTINGUISHER_EMPTY_BYPASS")
            if aid in first_seen_time
        ],
        "skill_observations": build_skill_observations(
            scenario, effective_seen, error_events
        ),
        "rag_grounding_refs": rag_references,
    }
