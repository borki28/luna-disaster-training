"""LUNA S15: Scenario Compiler — compiles difficulty-calibrated, apartment-compatible scenarios."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from components.scoring_engine.dag_scorer import SCENARIO_DAGS

REPO_ROOT = Path(__file__).resolve().parents[2]
APARTMENT_JSON = REPO_ROOT / "demo" / "apartment.json"

DIFFICULTY_PROFILES = {
    "beginner": {
        "label": "Başlangıç",
        "shaking_seconds": 10.0,
        "smoke_density": 0.45,
        "time_scale": 1.25,
        "spawn_offset": {"earthquake": (0.2, 0.55), "fire": (-0.2, 0.2)},
        "description": "Daha kısa sarsıntı, pencereden daha güvenli başlangıç ve geniş süre toleransı.",
    },
    "standard": {
        "label": "Standart",
        "shaking_seconds": 12.0,
        "smoke_density": 0.65,
        "time_scale": 1.0,
        "spawn_offset": {"earthquake": (0.0, 0.0), "fire": (0.0, 0.0)},
        "description": "Standart AFAD eğitim süresi ve 80 m² daire yerleşimi.",
    },
    "advanced": {
        "label": "İleri",
        "shaking_seconds": 15.0,
        "smoke_density": 0.85,
        "time_scale": 0.85,
        "spawn_offset": {"earthquake": (0.35, -0.75), "fire": (-0.45, -0.55)},
        "description": "Pencere/alev riskine daha yakın başlangıç, uzun sarsıntı ve yoğun duman baskısı.",
    },
}


def _load_apartment(layout_path: Path = APARTMENT_JSON) -> dict:
    if layout_path.exists():
        return json.loads(layout_path.read_text(encoding="utf-8"))
    return {
        "room": {"width": 10, "depth": 8, "height": 3.1},
        "spawn": {
            "earthquake": {"x": -0.45, "z": -1.96, "yaw": 0.16},
            "fire": {"x": 0.1, "z": 0.52, "yaw": -0.78},
        },
        "shakingSeconds": 12,
    }


def compile_scenario(
    scenario: str = "earthquake",
    difficulty: str = "standard",
    focus_skill: Optional[str] = None,
    layout_path: Path = APARTMENT_JSON,
) -> dict:
    """Compile a validated LUNA scenario specification compatible with apartment.json & Unity."""
    if scenario not in SCENARIO_DAGS:
        raise ValueError(f"Unsupported scenario: {scenario}")
    if difficulty not in DIFFICULTY_PROFILES:
        raise ValueError(f"Unsupported difficulty: {difficulty}")

    layout = _load_apartment(layout_path)
    profile = DIFFICULTY_PROFILES[difficulty]
    room = layout["room"]
    half_w = room["width"] / 2 - 0.65
    half_d = room["depth"] / 2 - 0.65

    base_spawn = layout["spawn"][scenario]
    dx, dz = profile["spawn_offset"][scenario]
    sx = round(max(-half_w, min(half_w, base_spawn["x"] + dx)), 2)
    sz = round(max(-half_d, min(half_d, base_spawn["z"] + dz)), 2)

    dag_nodes = SCENARIO_DAGS[scenario]
    expected_actions = [
        {
            "action_id": node.action_id,
            "weight": node.weight,
            "prerequisites": list(node.prerequisites),
            "target_max_sec": (
                round(node.target_max_sec * profile["time_scale"], 1)
                if node.target_max_sec is not None
                else None
            ),
        }
        for node in dag_nodes
    ]

    return {
        "component": "S15 Scenario Compiler",
        "scenario_id": f"{scenario}_{difficulty}_{focus_skill or 'general'}",
        "scenario": scenario,
        "difficulty": difficulty,
        "difficulty_label": profile["label"],
        "description": profile["description"],
        "focus_skill": focus_skill,
        "room_size_m": dict(room),
        "shaking_seconds": profile["shaking_seconds"] if scenario == "earthquake" else 0.0,
        "smoke_density": profile["smoke_density"] if scenario == "fire" else 0.0,
        "spawn": {"x": sx, "z": sz, "yaw": base_spawn["yaw"]},
        "expected_actions": expected_actions,
    }
