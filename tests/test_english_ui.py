"""Every Turkish sentence that the Python components send to the demo needs an English entry in demo/i18n.js."""

import ast
import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
I18N = (REPO_ROOT / "demo" / "i18n.js").read_text(encoding="utf-8")


def missing(texts):
    return [t for t in texts if f"'{t}':" not in I18N and f'"{t}":' not in I18N]


def assigned_strings(path, names):
    """Plain string constants assigned to the given variables."""
    tree = ast.parse((REPO_ROOT / path).read_text(encoding="utf-8"))
    return [
        node.value.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Assign)
        and any(isinstance(t, ast.Name) and t.id in names for t in node.targets)
        and isinstance(node.value, ast.Constant)
        and isinstance(node.value.value, str)
    ]


def test_debrief_texts_have_english():
    from components.debrief_agent.debrief import ACTION_META

    texts = [meta[key] for meta in ACTION_META.values() for key in ("label", "advice", "reflection")]
    assert missing(texts) == []


def test_director_and_hint_texts_have_english():
    from components.hint_policy.adaptive_copilot import STEP_TARGETS
    from components.persona_encoder.gmm_persona import PERSONA_ARCHETYPES

    texts = assigned_strings("components/ai_director/director.py", {"coach_message", "reason_tr", "cog_label"})
    assert len(texts) > 20
    texts += assigned_strings("components/session_analysis.py", {"behavioral_profile_tr"})
    texts += [prompt for _, prompt in STEP_TARGETS.values()]
    texts += [spec["label_tr"] for spec in PERSONA_ARCHETYPES.values()]
    assert missing(texts) == []


def test_real_cases_have_english():
    path = REPO_ROOT / "data" / "scenarios" / "real_life_scenarios.json"
    cases = json.loads(path.read_text(encoding="utf-8"))["scenarios"]
    assert missing([text for c in cases for text in (c["event_name"], c["training_lessons_tr"][0])]) == []
    assert [c["scenario_id"] for c in cases if f"  {c['scenario_id']}:" not in I18N] == []
