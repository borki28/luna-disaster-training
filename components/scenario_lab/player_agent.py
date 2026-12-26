"""LUNA S16: AI Player Agent — simulates persona-driven trainees in compiled scenarios."""

from __future__ import annotations

import random
from datetime import UTC, datetime

PERSONAS = ("expert", "cautious_novice", "rushed", "panicked")


def _build_pose_samples(
    spawn: dict, duration_sec: float, crouch_window: tuple[float, float], rng: random.Random
) -> list[dict]:
    samples = []
    steps = max(5, min(60, int(duration_sec / 0.8)))
    x, z = float(spawn["x"]), float(spawn["z"])
    for i in range(steps + 1):
        t = round((duration_sec * i) / steps, 2)
        frac = i / steps
        nx = x + (1.6 - x) * frac + rng.uniform(-0.08, 0.08)
        nz = z + (4.8 - z) * frac + rng.uniform(-0.08, 0.08)
        is_crouching = crouch_window[0] <= t <= crouch_window[1]
        samples.append(
            {
                "t_sec": t,
                "x": round(nx, 3),
                "y": 0.92 if is_crouching else 1.66,
                "z": round(nz, 3),
                "yaw_deg": round((frac * 140.0) % 360.0, 1),
                "pitch_deg": -8.0,
                "is_crouching": is_crouching,
                "speed_mps": round(1.1 if is_crouching else 2.0, 2),
                "hazard_distance_m": round(max(0.5, 1.2 + frac * 3.5), 2),
            }
        )
    return samples


def simulate_player_session(
    scenario_spec: dict,
    persona: str = "expert",
    user_id: str | None = None,
    seed: int = 42,
) -> dict:
    """Run an AI player persona through a compiled S15 scenario and emit a valid telemetry session."""
    if persona not in PERSONAS:
        raise ValueError(f"Unsupported persona: {persona}")

    rng = random.Random(seed)
    scenario = scenario_spec["scenario"]
    shaking = float(scenario_spec.get("shaking_seconds", 12.0))
    spawn = scenario_spec["spawn"]
    uid = user_id or f"ai_{persona}_{seed}"
    sid = f"sim_{scenario}_{persona}_{seed}"

    events = [
        {
            "t_sec": 0.0,
            "action_id": "SIM_START",
            "zone": "center",
            "is_error": False,
            "target_object": "Room",
            "details": "Simülasyon başladı",
        }
    ]

    if scenario == "earthquake":
        if persona == "expert":
            t1 = round(rng.uniform(1.8, 3.2), 2)
            t2 = round(t1 + rng.uniform(1.5, 2.8), 2)
            t_stop = round(shaking, 2)
            t3 = round(t_stop + rng.uniform(2.0, 4.0), 2)
            t4 = round(t3 + rng.uniform(2.0, 3.5), 2)
            t5 = round(t4 + rng.uniform(4.0, 7.0), 2)
            events.extend(
                [
                    {
                        "t_sec": t1,
                        "action_id": "MOVE_AWAY_FROM_WINDOW",
                        "zone": "safe_inner",
                        "is_error": False,
                        "target_object": "Window",
                        "details": "Pencereden uzaklaşıldı",
                    },
                    {
                        "t_sec": t2,
                        "action_id": "DROP_COVER_HOLD",
                        "zone": "desk_safe_zone",
                        "is_error": False,
                        "target_object": "SturdyDesk",
                        "details": "Çök-Kapan-Tutun yapıldı",
                    },
                    {
                        "t_sec": t_stop,
                        "action_id": "SHAKING_STOPPED",
                        "zone": "room",
                        "is_error": False,
                        "target_object": "Room",
                        "details": "Sarsıntı durdu",
                    },
                    {
                        "t_sec": t3,
                        "action_id": "CHECK_HAZARDS",
                        "zone": "east_wall",
                        "is_error": False,
                        "target_object": "BreakerBox",
                        "details": "Sigorta kontrol edildi",
                    },
                    {
                        "t_sec": t4,
                        "action_id": "GRAB_EMERGENCY_BAG",
                        "zone": "door_side",
                        "is_error": False,
                        "target_object": "EmergencyBag",
                        "details": "AFAD çantası alındı",
                    },
                    {
                        "t_sec": t5,
                        "action_id": "EVACUATE_EXIT",
                        "zone": "evacuation_stairs_bottom",
                        "is_error": False,
                        "target_object": "SafeLanding",
                        "details": "Merdivenden güvenli tahliye",
                    },
                ]
            )
            crouch_win = (t2, t_stop)
            duration = round(t5 + 1.0, 2)

        elif persona == "cautious_novice":
            t1 = round(rng.uniform(5.5, 9.5), 2)
            t2 = round(t1 + rng.uniform(2.0, 4.0), 2)
            t_stop = round(shaking, 2)
            t3 = round(t_stop + rng.uniform(3.5, 6.0), 2)
            t5 = round(t3 + rng.uniform(6.0, 9.0), 2)
            events.extend(
                [
                    {
                        "t_sec": t1,
                        "action_id": "MOVE_AWAY_FROM_WINDOW",
                        "zone": "safe_inner",
                        "is_error": False,
                        "target_object": "Window",
                        "details": "Pencereden uzaklaşıldı",
                    },
                    {
                        "t_sec": t2,
                        "action_id": "DROP_COVER_HOLD",
                        "zone": "desk_safe_zone",
                        "is_error": False,
                        "target_object": "SturdyDesk",
                        "details": "Çök-Kapan-Tutun yapıldı",
                    },
                    {
                        "t_sec": t_stop,
                        "action_id": "SHAKING_STOPPED",
                        "zone": "room",
                        "is_error": False,
                        "target_object": "Room",
                        "details": "Sarsıntı durdu",
                    },
                    {
                        "t_sec": t3,
                        "action_id": "CHECK_HAZARDS",
                        "zone": "east_wall",
                        "is_error": False,
                        "target_object": "BreakerBox",
                        "details": "Sigorta kontrol edildi",
                    },
                    {
                        "t_sec": t5,
                        "action_id": "EVACUATE_EXIT",
                        "zone": "evacuation_stairs_bottom",
                        "is_error": False,
                        "target_object": "SafeLanding",
                        "details": "Merdivenden güvenli tahliye",
                    },
                ]
            )
            crouch_win = (t2, t_stop)
            duration = round(t5 + 1.0, 2)

        elif persona == "rushed":
            t1 = round(rng.uniform(2.5, 4.5), 2)
            t_stop = round(shaking, 2)
            t_early_check = round(t_stop - 2.0, 2)
            t5 = round(t_stop + rng.uniform(3.0, 5.0), 2)
            events.extend(
                [
                    {
                        "t_sec": t1,
                        "action_id": "MOVE_AWAY_FROM_WINDOW",
                        "zone": "safe_inner",
                        "is_error": False,
                        "target_object": "Window",
                        "details": "Pencereden uzaklaşıldı",
                    },
                    {
                        "t_sec": t_early_check,
                        "action_id": "CHECK_HAZARDS",
                        "zone": "east_wall",
                        "is_error": False,
                        "target_object": "BreakerBox",
                        "details": "Sarsıntı bitmeden kontrol",
                    },
                    {
                        "t_sec": t_stop,
                        "action_id": "SHAKING_STOPPED",
                        "zone": "room",
                        "is_error": False,
                        "target_object": "Room",
                        "details": "Sarsıntı durdu",
                    },
                    {
                        "t_sec": t5,
                        "action_id": "EVACUATE_EXIT",
                        "zone": "evacuation_stairs_bottom",
                        "is_error": False,
                        "target_object": "SafeLanding",
                        "details": "Tahliye",
                    },
                ]
            )
            crouch_win = (0.0, 0.0)
            duration = round(t5 + 1.0, 2)

        else:  # panicked
            events.extend(
                [
                    {
                        "t_sec": 3.2,
                        "action_id": "EVACUATE_EXIT",
                        "zone": "exit_door",
                        "is_error": True,
                        "target_object": "ExitDoor",
                        "details": "Sarsıntı bitmeden kapı açıldı",
                    },
                    {
                        "t_sec": 6.8,
                        "action_id": "USE_ELEVATOR",
                        "zone": "hallway_elevator",
                        "is_error": True,
                        "target_object": "Elevator",
                        "details": "Afette asansör çağrıldı",
                    },
                    {
                        "t_sec": round(shaking, 2),
                        "action_id": "SHAKING_STOPPED",
                        "zone": "room",
                        "is_error": False,
                        "target_object": "Room",
                        "details": "Sarsıntı durdu",
                    },
                ]
            )
            crouch_win = (0.0, 0.0)
            duration = round(shaking + 2.0, 2)

    else:  # fire
        if persona == "expert":
            t1 = round(rng.uniform(2.5, 4.5), 2)
            t2 = round(t1 + rng.uniform(1.5, 2.5), 2)
            t3 = round(t2 + rng.uniform(3.0, 5.0), 2)
            t4 = round(t3 + rng.uniform(2.5, 4.0), 2)
            t5 = round(t4 + rng.uniform(4.0, 7.0), 2)
            events.extend(
                [
                    {
                        "t_sec": t1,
                        "action_id": "TRIGGER_FIRE_ALARM",
                        "zone": "door_side",
                        "is_error": False,
                        "target_object": "FireAlarm",
                        "details": "Yangın alarmı aktive edildi",
                    },
                    {
                        "t_sec": t2,
                        "action_id": "CROUCH_BELOW_SMOKE",
                        "zone": "center",
                        "is_error": False,
                        "target_object": "Room",
                        "details": "Duman altında çömelindi",
                    },
                    {
                        "t_sec": t3,
                        "action_id": "USE_EXTINGUISHER",
                        "zone": "fire_corner",
                        "is_error": False,
                        "target_object": "Extinguisher",
                        "details": "PASS ile yangın söndürüldü",
                    },
                    {
                        "t_sec": t4,
                        "action_id": "CHECK_DOOR_TEMP",
                        "zone": "exit_door",
                        "is_error": False,
                        "target_object": "ExitDoor",
                        "details": "Kapı sıcaklığı kontrol edildi",
                    },
                    {
                        "t_sec": t5,
                        "action_id": "EVACUATE_EXIT",
                        "zone": "evacuation_stairs_bottom",
                        "is_error": False,
                        "target_object": "SafeLanding",
                        "details": "Merdivenden güvenli tahliye",
                    },
                ]
            )
            crouch_win = (t2, t5)
            duration = round(t5 + 1.0, 2)

        elif persona == "cautious_novice":
            t1 = round(rng.uniform(7.0, 11.5), 2)
            t2 = round(t1 + rng.uniform(3.0, 5.0), 2)
            t4 = round(t2 + rng.uniform(4.0, 6.0), 2)
            t5 = round(t4 + rng.uniform(5.0, 8.0), 2)
            events.extend(
                [
                    {
                        "t_sec": t1,
                        "action_id": "TRIGGER_FIRE_ALARM",
                        "zone": "door_side",
                        "is_error": False,
                        "target_object": "FireAlarm",
                        "details": "Yangın alarmı aktive edildi",
                    },
                    {
                        "t_sec": t2,
                        "action_id": "CROUCH_BELOW_SMOKE",
                        "zone": "center",
                        "is_error": False,
                        "target_object": "Room",
                        "details": "Duman altında çömelindi",
                    },
                    {
                        "t_sec": t4,
                        "action_id": "CHECK_DOOR_TEMP",
                        "zone": "exit_door",
                        "is_error": False,
                        "target_object": "ExitDoor",
                        "details": "Kapı sıcaklığı kontrol edildi",
                    },
                    {
                        "t_sec": t5,
                        "action_id": "EVACUATE_EXIT",
                        "zone": "evacuation_stairs_bottom",
                        "is_error": False,
                        "target_object": "SafeLanding",
                        "details": "Merdivenden güvenli tahliye",
                    },
                ]
            )
            crouch_win = (t2, t5)
            duration = round(t5 + 1.0, 2)

        elif persona == "rushed":
            events.extend(
                [
                    {
                        "t_sec": 4.2,
                        "action_id": "USE_EXTINGUISHER",
                        "zone": "fire_corner",
                        "is_error": False,
                        "target_object": "Extinguisher",
                        "details": "Alarm öncesi müdahale",
                    },
                    {
                        "t_sec": 9.0,
                        "action_id": "TRIGGER_FIRE_ALARM",
                        "zone": "door_side",
                        "is_error": False,
                        "target_object": "FireAlarm",
                        "details": "Gecikmeli alarm",
                    },
                    {
                        "t_sec": 15.5,
                        "action_id": "EVACUATE_EXIT",
                        "zone": "evacuation_stairs_bottom",
                        "is_error": False,
                        "target_object": "SafeLanding",
                        "details": "Kapı kontrolsüz tahliye",
                    },
                ]
            )
            crouch_win = (0.0, 0.0)
            duration = 17.0

        else:  # panicked
            events.extend(
                [
                    {
                        "t_sec": 4.0,
                        "action_id": "USE_ELEVATOR",
                        "zone": "hallway_elevator",
                        "is_error": True,
                        "target_object": "Elevator",
                        "details": "Yangında asansör çağrıldı",
                    },
                    {
                        "t_sec": 7.5,
                        "action_id": "USE_ELEVATOR",
                        "zone": "hallway_elevator",
                        "is_error": True,
                        "target_object": "Elevator",
                        "details": "Tekrar asansör çağrıldı",
                    },
                ]
            )
            crouch_win = (0.0, 0.0)
            duration = 10.0

    pose_samples = _build_pose_samples(spawn, duration, crouch_win, rng)
    return {
        "schema_version": "1.0.0",
        "session_id": sid,
        "user_id": uid,
        "scenario": scenario,
        "control_mode": "wasd_walk",
        "room_size_m": dict(scenario_spec["room_size_m"]),
        "started_at_utc": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "duration_sec": duration,
        "events": events,
        "pose_samples": pose_samples,
    }
