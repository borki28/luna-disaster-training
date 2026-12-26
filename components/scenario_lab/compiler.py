"""LUNA S15: Scenario Compiler — compiles difficulty-calibrated, apartment-compatible scenarios."""

from __future__ import annotations

import json
from pathlib import Path

from components.scoring_engine.dag_scorer import SCENARIO_DAGS

REPO_ROOT = Path(__file__).resolve().parents[2]
APARTMENT_JSON = REPO_ROOT / "demo" / "apartment.json"
REAL_SCENARIOS_JSON = REPO_ROOT / "data" / "scenarios" / "real_life_scenarios.json"

DIFFICULTY_PROFILES: dict[str, dict] = {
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
    focus_skill: str | None = None,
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
                round(node.target_max_sec * profile["time_scale"], 1) if node.target_max_sec is not None else None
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


def _load_real_scenarios(real_json_path: Path = REAL_SCENARIOS_JSON) -> list[dict]:
    if not real_json_path.exists():
        return []
    payload = json.loads(real_json_path.read_text(encoding="utf-8"))
    return list(payload.get("scenarios", []))


def compile_real_case_scenario(
    scenario_id: str,
    layout_path: Path = APARTMENT_JSON,
    real_json_path: Path = REAL_SCENARIOS_JSON,
) -> dict:
    """Compile one of the 18 verified real-life Turkish disaster cases into a playable 3D scenario."""
    cases = _load_real_scenarios(real_json_path)
    case = next((c for c in cases if c.get("scenario_id") == scenario_id), None)
    if not case:
        raise ValueError(f"Real-life scenario not found: {scenario_id}")

    scenario = case["scenario"]
    blob = " ".join(
        [
            case.get("title", ""),
            case.get("event_name", ""),
            case.get("setting", ""),
            case.get("survivor_testimony_summary", ""),
            " ".join(case.get("critical_errors_or_hazards", [])),
        ]
    ).lower()

    is_night = any(k in blob for k in ("gece", "karanlık", "04:17", "03:02", "gölcük", "6 şubat", "elektrik"))
    is_daylight = any(k in blob for k in ("izmir", "gündüz", "öğlen", "okul", "14:51"))
    blackout_risk = is_night or ("elektrik" in blob) or ("karanlık" in blob)
    dense_smoke = any(k in blob for k in ("duman", "otel", "kartalkaya", "otopark", "yurt", "koridor", "zehirli"))
    has_aftershock = any(k in blob for k in ("artçı", "ikinci", "tekrar", "7.6", "uzun"))
    sudden_jolt = any(k in blob for k in ("10 saniye", "aniden", "bir anda", "üşüme", "gecikmiş"))
    empty_extinguisher = scenario == "fire" and any(
        k in blob for k in ("boş çıkan", "boş tüp", "empty_extinguisher", "tüp boş")
    )
    hot_door = scenario == "fire" and any(
        k in blob for k in ("ıslak havlu", "kapı sıcak", "otel", "kartalkaya", "mahsur", "koridor duman")
    )
    gas_leak_risk = scenario == "earthquake" and any(
        k in blob for k in ("gaz", "sigorta", "yangın", "6 şubat", "gölcük")
    )

    if is_night:
        theme = "night_storm"
    elif is_daylight:
        theme = "daylight_bright"
    elif dense_smoke:
        theme = "dusk_amber"
    else:
        theme = "sunset_home"

    difficulty = "advanced" if (blackout_risk and (dense_smoke or sudden_jolt or has_aftershock)) else "standard"
    base_spec = compile_scenario(scenario=scenario, difficulty=difficulty, layout_path=layout_path)

    if scenario == "earthquake":
        shaking_sec = 14 if has_aftershock else (11 if sudden_jolt else 13)
        variation_3d = {
            "id": scenario_id,
            "label": f"Gerçek Vaka · {case['event_name'][:32]}",
            "theme": theme,
            "brief": f"{case['event_name']} ({case['location']}): {case['training_lessons_tr'][0] if case.get('training_lessons_tr') else case['title']}",
            "shakingSeconds": shaking_sec,
            "pWaveSec": 0.9 if sudden_jolt else 2.0,
            "crackAt": 3.8 if sudden_jolt else 5.0,
            "blackoutAt": 4.6 if blackout_risk else None,
            "aftershockAt": (shaking_sec + 4.5) if has_aftershock else None,
            "spawn": base_spec["spawn"],
            "ambientLight": 0.88 if is_night else (1.12 if is_daylight else 1.0),
            "crisisTwists": {
                "hotDoor": False,
                "emptyExtinguisher": False,
                "gasLeakRisk": gas_leak_risk,
            },
        }
    else:
        variation_3d = {
            "id": scenario_id,
            "label": f"Gerçek Vaka · {case['event_name'][:32]}",
            "theme": theme,
            "brief": f"{case['event_name']} ({case['location']}): {case['training_lessons_tr'][0] if case.get('training_lessons_tr') else case['title']}",
            "shakingSeconds": 0,
            "blackoutAt": 5.5 if blackout_risk else None,
            "smokeFogStanding": 0.135 if dense_smoke else 0.095,
            "fireGrowthRate": 0.03 if dense_smoke else 0.02,
            "spawn": base_spec["spawn"],
            "ambientLight": 0.82 if is_night else 0.96,
            "crisisTwists": {
                "hotDoor": hot_door,
                "emptyExtinguisher": empty_extinguisher,
                "gasLeakRisk": False,
            },
        }

    base_spec["scenario_id"] = scenario_id
    base_spec["real_case"] = {
        "scenario_id": scenario_id,
        "scenario": scenario,
        "title": case["title"],
        "event_name": case["event_name"],
        "event_date": case["event_date"],
        "location": case["location"],
        "narrator": case["narrator"],
        "summary": case["survivor_testimony_summary"],
        "quote": case["verified_quotes"][0] if case.get("verified_quotes") else "",
        "lessons": case.get("training_lessons_tr", []),
        "publisher": case.get("source", {}).get("publisher", ""),
        "source_url": case.get("source", {}).get("url", ""),
        "blackout_risk": blackout_risk,
        "dense_smoke": dense_smoke,
    }
    base_spec["variation_3d"] = variation_3d
    return base_spec


def recommend_real_case_for_mastery(
    mastery_by_skill: dict | None = None,
    scenario: str | None = None,
    real_json_path: Path = REAL_SCENARIOS_JSON,
) -> dict:
    """Select the real-life disaster case that best targets the learner's weakest BKT skill."""
    cases = _load_real_scenarios(real_json_path)
    if not cases:
        raise ValueError("No real-life scenarios available")
    if scenario in ("earthquake", "fire"):
        filtered = [c for c in cases if c.get("scenario") == scenario]
        if filtered:
            cases = filtered

    mastery = mastery_by_skill or {}
    weakest_skill = None
    if mastery:
        relevant = [
            (k, float(v))
            for k, v in mastery.items()
            if not scenario or k.startswith("eq_" if scenario == "earthquake" else "fire_")
        ]
        if relevant:
            weakest_skill = min(relevant, key=lambda kv: kv[1])[0]

    skill_to_actions = {
        "eq_drop_cover_hold": {"DROP_COVER_HOLD", "MOVE_AWAY_FROM_WINDOW"},
        "eq_hazard_check": {"CHECK_HAZARDS", "GRAB_EMERGENCY_BAG"},
        "eq_safe_evacuation": {"EVACUATE_EXIT"},
        "fire_alarm_alert": {"TRIGGER_FIRE_ALARM"},
        "fire_pass_extinguisher": {"USE_EXTINGUISHER"},
        "fire_smoke_evacuation": {"CROUCH_BELOW_SMOKE", "CHECK_DOOR_TEMP", "EVACUATE_EXIT"},
    }
    target_actions = skill_to_actions.get(weakest_skill or "", set())

    best_case = cases[0]
    best_score = -1
    for c in cases:
        obs = set(c.get("dag_actions_observed", []))
        overlap = len(obs & target_actions)
        if overlap > best_score:
            best_score = overlap
            best_case = c

    compiled = compile_real_case_scenario(best_case["scenario_id"], real_json_path=real_json_path)
    compiled["recommended_for_skill"] = weakest_skill or "general"
    return compiled
