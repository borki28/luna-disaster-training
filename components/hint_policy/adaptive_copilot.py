"""LUNA S9 Hint Policy Compiler & S10 Runtime Hint Agent (AdaptiveCoPilot + Delayed Signaling).

Implements the exact theoretical formulations synthesized in LUNA S9 & S10 SLRs:
  - S9 First-Hint Delay Equation (De Bruyne et al., 2026; Wen et al., IEEE VR 2025):
        Delta_t_hint(u, v) = Delta_t_base * [1 + alpha * (theta_u - b_v)
                                               + beta * gamma_hasty
                                               - delta * gamma_hesitant]
  - S9 Learning-Curve Assistance Fading (Sehr et al., 2022; Yang et al., 2024):
        Mastery-gated max scaffolding ceiling to prevent expertise reversal.
  - S10 Graduated Scaffolding Ladder (L0 -> L3) + Refractory Cooldown (T_cool >= 12s)
    with hard deterministic safety override (L3) for critical hazard breaches.
"""

from __future__ import annotations

from typing import Optional

HINT_LEVEL_LABELS = {
    0: "L0 · Bağımsız Keşif (Sessiz)",
    1: "L1 · Mekânsal Görsel İşaret",
    2: "L2 · Kısa Yönlendirici İpucu",
    3: "L3 · Acil Güvenlik Müdahalesi",
}

STEP_TARGETS = {
    "MOVE_AWAY_FROM_WINDOW": ("desk", "Pencereden uzaklaş, sol köşedeki ahşap masaya yönel."),
    "DROP_COVER_HOLD": ("desk", "Sağlam ahşap masanın yanında C veya E ile Çök-Kapan-Tutun yap."),
    "CHECK_HAZARDS": ("breaker", "Doğu duvarındaki sigorta kutusunu E ile kontrol et."),
    "GRAB_EMERGENCY_BAG": ("kit", "Kapı yanındaki kırmızı AFAD afet çantasını E ile al."),
    "TRIGGER_FIRE_ALARM": ("alarm", "Kapı sağındaki kırmızı yangın alarm butonuna E ile bas."),
    "CROUCH_BELOW_SMOKE": (None, "Duman yukarıda birikiyor — hemen C ile çömel veya X ile sürün."),
    "USE_EXTINGUISHER": ("ext", "Güneydoğu köşedeki kırmızı yangın tüpüne yaklaşıp E ile PASS uygula."),
    "CHECK_DOOR_TEMP": ("door", "Çıkış kapısına yaklaşıp E ile kapı sıcaklığını kontrol et."),
    "SEAL_DOOR_GAP": ("door", "Kapı aşırı sıcak! Kapı altını E ile ıslak havluyla izole et."),
    "SIGNAL_AT_WINDOW": ("window", "Kuzey penceresine yaklaşıp E ile 112 ve itfaiyeye sinyal ver."),
    "EVACUATE_EXIT": ("door", "Çıkış kapısını açıp asansöre binmeden sağdaki merdivenlerden in."),
}


def compile_hint_policy(
    *,
    mean_mastery: float,
    persona_posteriors: dict,
    difficulty: str = "standard",
    base_delay_sec: float = 7.0,
    exam_mode: bool = False,
) -> dict:
    """S9 Hint Policy Compiler: compiles persona- & mastery-calibrated scaffolding policy."""
    diff_b = {"beginner": 0.35, "standard": 0.55, "advanced": 0.72}.get(difficulty, 0.55)
    gamma_hasty = float(persona_posteriors.get("hasty", 0.0))
    gamma_hesitant = float(persona_posteriors.get("hesitant", 0.0))

    # S9 SLR Equation: Delta_t_hint = Delta_t_base * [1 + alpha*(theta - b) + beta*gamma_hasty - delta*gamma_hesitant]
    alpha, beta, delta = 0.65, 0.40, 0.48
    scale = 1.0 + alpha * (mean_mastery - diff_b) + beta * gamma_hasty - delta * gamma_hesitant
    first_hint_delay = round(max(3.0, min(14.0, base_delay_sec * scale)), 2)

    # S9 Assistance Fading (ZPD Ceiling): fade unsolicited hints as mastery rises
    if exam_mode:
        max_unsolicited_level = 0
    elif mean_mastery >= 0.85:
        max_unsolicited_level = 1
    else:
        max_unsolicited_level = 2

    # S10 SLR Law: refractory cooldown >= 12s for non-safety prompts
    refractory_cooldown_sec = 12.0 if mean_mastery < 0.75 else 15.0

    return {
        "component": "S9 Hint Policy Compiler (AdaptiveCoPilot)",
        "first_hint_delay_sec": first_hint_delay,
        "refractory_cooldown_sec": refractory_cooldown_sec,
        "max_unsolicited_level": max_unsolicited_level,
        "exam_mode": exam_mode,
        "fading_active": mean_mastery >= 0.85,
    }


def evaluate_runtime_hint(
    *,
    policy: dict,
    next_step_id: Optional[str],
    hesitation_sec: float,
    hazard_exposure: float,
    seconds_since_last_hint: float,
    safety_override_message: Optional[str] = None,
) -> dict:
    """S10 Runtime Hint Agent: selects graduated scaffolding level L0..L3."""
    target_id, concise_prompt = STEP_TARGETS.get(next_step_id or "", (None, None))
    delay = float(policy.get("first_hint_delay_sec", 7.0))
    cooldown = float(policy.get("refractory_cooldown_sec", 12.0))
    max_unsolicited = int(policy.get("max_unsolicited_level", 2))

    # Hard deterministic safety override (L3) — bypasses refractory cooldown & exam lockouts
    if safety_override_message or hazard_exposure >= 0.72:
        return {
            "component": "S10 Runtime Hint Agent",
            "level": 3,
            "level_label_tr": HINT_LEVEL_LABELS[3],
            "channel": "voice_and_spatial_override",
            "target_object": target_id,
            "prompt_tr": safety_override_message or concise_prompt,
            "cooldown_blocked": False,
        }

    # Refractory cooldown check for non-safety hints
    if seconds_since_last_hint < cooldown:
        return {
            "component": "S10 Runtime Hint Agent",
            "level": 0,
            "level_label_tr": HINT_LEVEL_LABELS[0],
            "channel": "none",
            "target_object": None,
            "prompt_tr": None,
            "cooldown_blocked": True,
        }

    # Graduated scaffolding ladder (L1 spatial glow -> L2 concise guidance)
    if max_unsolicited >= 2 and hesitation_sec >= delay:
        return {
            "component": "S10 Runtime Hint Agent",
            "level": 2,
            "level_label_tr": HINT_LEVEL_LABELS[2],
            "channel": "spatial_and_concise_voice",
            "target_object": target_id,
            "prompt_tr": concise_prompt,
            "cooldown_blocked": False,
        }

    if max_unsolicited >= 1 and hesitation_sec >= delay * 0.55 and target_id:
        return {
            "component": "S10 Runtime Hint Agent",
            "level": 1,
            "level_label_tr": HINT_LEVEL_LABELS[1],
            "channel": "spatial_glow_only",
            "target_object": target_id,
            "prompt_tr": None,
            "cooldown_blocked": False,
        }

    return {
        "component": "S10 Runtime Hint Agent",
        "level": 0,
        "level_label_tr": HINT_LEVEL_LABELS[0],
        "channel": "none",
        "target_object": None,
        "prompt_tr": None,
        "cooldown_blocked": False,
    }
