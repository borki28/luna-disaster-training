"""LUNA S17: Scenario Critic — automated solvability, discrimination & safety auditing."""

from __future__ import annotations

from pathlib import Path

from components.debrief_agent.debrief import generate_debrief
from components.scenario_lab.player_agent import PERSONAS, simulate_player_session
from components.scoring_engine.dag_scorer import score_telemetry_session
from data.scripts.rag_search import CHUNKS_PATH


def evaluate_scenario(scenario_spec: dict, chunks_path: Path = CHUNKS_PATH) -> dict:
    """Audit a compiled S15 scenario using S16 AI Player Agents, S3 Scorer & S13 Guardian."""
    room = scenario_spec["room_size_m"]
    spawn = scenario_spec["spawn"]
    half_w = room["width"] / 2
    half_d = room["depth"] / 2

    bounds_ok = abs(spawn["x"]) <= half_w - 0.35 and abs(spawn["z"]) <= half_d - 0.35

    persona_scores: dict[str, float] = {}
    persona_gates: dict[str, bool] = {}
    panicked_report: dict = {}

    for idx, persona in enumerate(PERSONAS):
        session = simulate_player_session(scenario_spec, persona=persona, seed=100 + idx)
        report = score_telemetry_session(session)
        persona_scores[persona] = report["final_score"]
        persona_gates[persona] = report["critical_error_gate_passed"]
        if persona == "panicked":
            panicked_report = report

    solvable_ok = persona_scores["expert"] >= 90.0 and persona_gates["expert"]
    discrimination = round(persona_scores["expert"] - persona_scores["panicked"], 2)
    discrimination_ok = discrimination >= 40.0

    debrief = generate_debrief(panicked_report, chunks_path=chunks_path, use_llm=False)
    guardian_ok = bool(debrief["guardian"]["passed"]) and debrief["guardian"]["grounded_citation_count"] >= 1

    checks = [
        {
            "name": "spawn_within_room_bounds",
            "passed": bounds_ok,
            "detail": f"Başlangıç ({spawn['x']}, {spawn['z']}) 80 m² sınır içinde",
        },
        {
            "name": "expert_solvability",
            "passed": solvable_ok,
            "detail": f"Uzman ajan puanı: {persona_scores['expert']}/100",
        },
        {
            "name": "persona_discrimination",
            "passed": discrimination_ok,
            "detail": f"Uzman-Panik farkı: {discrimination} puan",
        },
        {
            "name": "guardian_afad_grounding",
            "passed": guardian_ok,
            "detail": f"S13 Guardian: {debrief['guardian']['status']} ({debrief['guardian']['grounded_citation_count']} kaynak)",
        },
    ]

    passed_count = sum(1 for c in checks if c["passed"])
    quality_score = round((passed_count / len(checks)) * 100.0, 1)
    approved = all(c["passed"] for c in checks)

    return {
        "component": "S17 Scenario Critic",
        "scenario_id": scenario_spec["scenario_id"],
        "approved": approved,
        "quality_score": quality_score,
        "persona_scores": persona_scores,
        "discrimination_gap": discrimination,
        "checks": checks,
    }
