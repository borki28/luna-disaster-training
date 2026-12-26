"""LUNA Real-Time Adaptive AI Disaster Director.

Monitors live 3D telemetry (position, posture, movement jitter, hesitation/normalcy bias,
hazard proximity, completed AFAD actions) together with the student's BKT mastery profile
to dynamically adapt disaster realism and coaching in real time:
  - High mastery / calm progress -> realistic escalations (power blackout, aftershock,
    smoke surge / flame flare-up, hot-door hazard) grounded in real-life disaster cases.
  - Freeze / hesitation / panic / low mastery -> calm, spatially-aware AFAD voice & HUD
    interventions while suppressing unfair cascading escalations.

Every decision includes an Explainable AI (XAI) Turkish rationale (`reason_tr`) and is
validated against S13 Guardian safety rules.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from components.guardian.validator import validate_text
from components.hint_policy.adaptive_copilot import compile_hint_policy, evaluate_runtime_hint
from components.persona_encoder.gmm_persona import encode_behavioral_persona


@dataclass
class DirectorDecision:
    cognitive_state: str
    cognitive_label_tr: str
    panic_index: float
    hesitation_sec: float
    hazard_exposure_score: float
    difficulty_pressure: float
    inject_event: str | None
    inject_payload: dict
    coach_message: str | None
    reason_tr: str
    xai_factors: list[str] = field(default_factory=list)
    persona: dict = field(default_factory=dict)
    hint_policy: dict = field(default_factory=dict)
    runtime_hint: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "cognitive_state": self.cognitive_state,
            "cognitive_label_tr": self.cognitive_label_tr,
            "panic_index": round(self.panic_index, 3),
            "hesitation_sec": round(self.hesitation_sec, 2),
            "hazard_exposure_score": round(self.hazard_exposure_score, 3),
            "difficulty_pressure": round(self.difficulty_pressure, 3),
            "inject_event": self.inject_event,
            "inject_payload": self.inject_payload,
            "coach_message": self.coach_message,
            "reason_tr": self.reason_tr,
            "xai_factors": self.xai_factors,
            "persona": self.persona,
            "hint_policy": self.hint_policy,
            "runtime_hint": self.runtime_hint,
        }


def _estimate_panic_and_hesitation(
    recent_poses: list[dict], scenario: str, shaking_active: bool
) -> tuple[float, float]:
    """Compute panic_index (0..1) and hesitation_sec from recent pose samples."""
    if len(recent_poses) < 2:
        return 0.0, 0.0

    yaw_reversals = 0
    prev_dyaw = 0.0
    total_abs_dyaw = 0.0
    high_speed_samples = 0
    stationary_sec = 0.0
    upright_smoke_samples = 0

    for a, b in zip(recent_poses, recent_poses[1:]):
        dt = max(0.05, float(b.get("t_sec", 0.0)) - float(a.get("t_sec", 0.0)))
        dyaw = float(b.get("yaw_deg", 0.0)) - float(a.get("yaw_deg", 0.0))
        # Wrap to [-180, 180]
        dyaw = ((dyaw + 180.0) % 360.0) - 180.0
        total_abs_dyaw += abs(dyaw)
        if abs(dyaw) > 18.0 and prev_dyaw != 0.0 and (dyaw * prev_dyaw < 0):
            yaw_reversals += 1
        if abs(dyaw) > 10.0:
            prev_dyaw = dyaw

        spd = float(b.get("speed_mps", 0.0))
        crouching = bool(b.get("is_crouching", False))
        if spd > 3.1 and (shaking_active or scenario == "fire"):
            high_speed_samples += 1
        if spd < 0.12 and not crouching:
            stationary_sec += dt
        if scenario == "fire" and not crouching:
            upright_smoke_samples += 1

    n = max(1, len(recent_poses) - 1)
    yaw_jitter = min(1.0, (yaw_reversals / 4.0) * 0.55 + (total_abs_dyaw / (n * 55.0)) * 0.45)
    sprint_panic = min(1.0, high_speed_samples / max(2, n * 0.5))
    smoke_panic = (upright_smoke_samples / n) * 0.35 if scenario == "fire" else 0.0

    panic_index = min(1.0, 0.55 * yaw_jitter + 0.30 * sprint_panic + smoke_panic)
    return panic_index, stationary_sec


def _mean_mastery_for_scenario(mastery_by_skill: dict, scenario: str) -> float:
    prefix = "eq_" if scenario == "earthquake" else "fire_"
    vals = [float(v) for k, v in (mastery_by_skill or {}).items() if k.startswith(prefix)]
    if not vals:
        return 0.5
    return sum(vals) / len(vals)


class AIDisasterDirector:
    """Stateless-friendly real-time adaptive disaster director."""

    @staticmethod
    def evaluate(payload: dict) -> DirectorDecision:
        scenario = str(payload.get("scenario", "earthquake"))
        elapsed = float(payload.get("elapsed_sec", 0.0))
        shaking_active = bool(payload.get("shaking_active", False))
        blackout_active = bool(payload.get("blackout_active", False))
        fire_extinguished = bool(payload.get("fire_extinguished", False))
        door_opened = bool(payload.get("door_opened", False))
        hot_door_detected = bool(payload.get("hot_door_detected", False))
        door_sealed = bool(payload.get("door_sealed", False))
        posture = str(payload.get("posture", "stand"))
        completed = set(payload.get("completed_actions", []))
        fired_injects = set(payload.get("fired_injects", []))
        recent_poses = list(payload.get("recent_poses", []))[-18:]
        mastery_by_skill = payload.get("mastery_by_skill") or {}
        real_case = payload.get("real_case") or {}

        # Spatial telemetry
        x = float(payload.get("x", 0.0))
        z = float(payload.get("z", 0.0))
        dist_window = float(payload.get("dist_window", 4.0))
        dist_desk = float(payload.get("dist_desk", 3.0))
        dist_elevator = float(payload.get("dist_elevator", 6.0))
        dist_fire = float(payload.get("dist_fire", 4.0))

        panic_index, hesitation_sec = _estimate_panic_and_hesitation(recent_poses, scenario, shaking_active)
        mean_mastery = _mean_mastery_for_scenario(mastery_by_skill, scenario)

        # Compute live hazard exposure (0..1)
        exposure = 0.0
        xai_factors: list[str] = []

        if scenario == "earthquake":
            if shaking_active and dist_window < 2.2:
                exposure = max(exposure, min(1.0, (2.2 - dist_window) / 1.8))
                xai_factors.append(f"Pencere cam riskine yakınlık ({dist_window:.1f}m)")
            if shaking_active and "DROP_COVER_HOLD" not in completed and elapsed > 4.0 and posture == "stand":
                exposure = max(exposure, 0.72)
                xai_factors.append("Sarsıntı sırasında ayakta/korumasız pozisyon")
        else:
            if not fire_extinguished and z < 4.0 and posture == "stand" and elapsed > 3.5:
                exposure = max(exposure, 0.78)
                xai_factors.append("Yoğun duman tabakasında ayakta ilerleme")
            if not fire_extinguished and dist_fire < 1.35:
                exposure = max(exposure, 0.85)
                xai_factors.append(f"Alev kaynağına aşırı yakınlık ({dist_fire:.1f}m)")

        if door_opened and dist_elevator < 2.0:
            exposure = max(exposure, 0.95)
            xai_factors.append("Koridorda tehlikeli asansör bölgesine yönelim")

        # Determine cognitive state
        if exposure >= 0.7:
            cog_state = "HIGH_RISK_EXPOSURE"
            cog_label = "Yüksek Tehlike Maruziyeti"
        elif panic_index >= 0.62:
            cog_state = "PANIC_ERRATIC"
            cog_label = "Panik / Düzensiz Hareket"
            xai_factors.append(f"Yüksek bakış/hareket savrulması (panik={panic_index:.2f})")
        elif hesitation_sec >= 3.2 and elapsed >= 3.8 and not (shaking_active and "DROP_COVER_HOLD" in completed):
            cog_state = "HESITATING_FREEZE"
            cog_label = "Tereddüt / Donma (Normalcy Bias)"
            xai_factors.append(f"{hesitation_sec:.1f} sn hareketsiz bekleme")
        elif mean_mastery >= 0.72 and len(completed) >= 2 and panic_index < 0.35:
            cog_state = "MASTERING"
            cog_label = "Kontrollü & Hızlı (Ustalık)"
            xai_factors.append(f"Yüksek BKT ustalığı ({int(mean_mastery * 100)}%)")
        else:
            cog_state = "CALM_PROGRESSING"
            cog_label = "Sakin & İlerliyor"

        # Adaptive difficulty pressure (0.2 = supportive .. 1.0 = intense realism)
        pressure = (
            0.5
            + (mean_mastery - 0.5) * 0.55
            - (panic_index * 0.25)
            - (0.2 if cog_state == "HESITATING_FREEZE" else 0.0)
        )
        if real_case.get("blackout_risk") or real_case.get("dense_smoke"):
            pressure += 0.12
        pressure = max(0.2, min(1.0, pressure))

        inject_event: str | None = None
        inject_payload: dict = {}
        coach_message: str | None = None
        reason_tr = "Oyuncu akışı izleniyor; ek müdahale gerekmedi."

        # --- 1. SAFETY-FIRST COACHING INTERVENTIONS (when player is at risk / frozen / panicking) ---
        if hot_door_detected and not door_sealed and "COACH_HOT_DOOR_BRANCH" not in fired_injects:
            inject_event = "COACH_CALM_INTERVENTION"
            inject_payload = {"tag": "COACH_HOT_DOOR_BRANCH", "urgency": "high"}
            coach_message = "Kapı aşırı sıcak! Kapıyı kesinlikle açma — kapı altını ıslak havluyla kapat (E) ve pencereden kurtarma sinyali ver."
            reason_tr = (
                "Sıcak kapı tespit edildi; AFAD Oda İzolasyonu (Shelter-in-Place) alternatif kararına yönlendirildi."
            )

        elif door_opened and dist_elevator < 2.0 and "COACH_ELEVATOR_WARN" not in fired_injects:
            inject_event = "COACH_CALM_INTERVENTION"
            inject_payload = {"tag": "COACH_ELEVATOR_WARN", "urgency": "high"}
            coach_message = "Dur! Asansör afet anında ölümcül tuzaktır; hemen sağdaki yeşil tahliye merdivenine yönel."
            reason_tr = "Koridorda asansör bölgesine yaklaşım algılandı; kritik hata öncesi uyarı verildi."

        elif (
            cog_state == "HIGH_RISK_EXPOSURE"
            and scenario == "earthquake"
            and shaking_active
            and "COACH_WINDOW_COVER" not in fired_injects
        ):
            inject_event = "COACH_CALM_INTERVENTION"
            inject_payload = {"tag": "COACH_WINDOW_COVER", "urgency": "high"}
            if dist_window < 2.2:
                coach_message = (
                    "Pencere camına çok yakınsın! Hemen iç tarafa, sol köşedeki sağlam ahşap masanın yanına çömel."
                )
            else:
                coach_message = (
                    "Sarsıntı sürüyor! Ayakta bekleme, sağlam masanın yanında C tuşuyla Çök-Kapan-Tutun yap."
                )
            reason_tr = "Sarsıntı sırasında yüksek riskli konum/duruş algılandı; yönlendirici koçluk devreye alındı."

        elif (
            cog_state == "HIGH_RISK_EXPOSURE"
            and scenario == "fire"
            and not fire_extinguished
            and "COACH_SMOKE_LOW" not in fired_injects
        ):
            inject_event = "COACH_CALM_INTERVENTION"
            inject_payload = {"tag": "COACH_SMOKE_LOW", "urgency": "high"}
            coach_message = (
                "Zehirli duman yukarıda birikiyor! Hemen C ile çömel veya X ile sürünerek temiz hava tabakasına in."
            )
            reason_tr = "Dumanlı ortamda ayakta kalma tespit edildi; solunum güvenliği uyarısı gönderildi."

        elif cog_state == "HESITATING_FREEZE" and "COACH_FREEZE_NUDGE" not in fired_injects:
            inject_event = "COACH_CALM_INTERVENTION"
            inject_payload = {"tag": "COACH_FREEZE_NUDGE", "urgency": "medium"}
            if scenario == "earthquake":
                if shaking_active:
                    coach_message = "Sakin ol, donup kalma. Pencereden uzaklaşıp sağlam ahşap masanın yanına çömel."
                elif "CHECK_HAZARDS" not in completed:
                    coach_message = (
                        "Sarsıntı durdu. Doğu duvarındaki sigorta kutusunu kontrol edip kırmızı afet çantanı al."
                    )
                else:
                    coach_message = "Çıkış kapısına ilerleyip E ile aç ve sağdaki tahliye merdivenlerinden in."
            else:
                if "TRIGGER_FIRE_ALARM" not in completed:
                    coach_message = "Vakit kaybetme! Kapının sağındaki kırmızı yangın alarm butonuna bas ve çömel."
                elif not fire_extinguished:
                    coach_message = (
                        "Duman altında çömelerek güneydoğu köşedeki kırmızı yangın tüpüne ulaşıp PASS uygula."
                    )
                else:
                    coach_message = "Çıkış kapısının sıcaklığını E ile kontrol et, ardından merdivenlerden tahliye ol."
            reason_tr = (
                f"Normalcy bias / tereddüt ({hesitation_sec:.1f} sn) algılandı; sakin adım yönlendirmesi yapıldı."
            )

        # --- 2. ADAPTIVE REALISM ESCALATIONS (when player is capable & progressing) ---
        elif scenario == "earthquake":
            # A) Sudden realistic power blackout if night/blackout-risk case or mastering player
            if (
                not blackout_active
                and "INJECT_BLACKOUT" not in fired_injects
                and elapsed >= 5.5
                and (real_case.get("blackout_risk") or (pressure >= 0.56 and "DROP_COVER_HOLD" in completed))
            ):
                inject_event = "INJECT_BLACKOUT"
                inject_payload = {"tag": "INJECT_BLACKOUT", "auto_flashlight_delay": 1.1}
                coach_message = (
                    "Şebeke elektriği kesildi! Panik yapma, F tuşuyla el fenerini kullanıp güvenli pozisyonunu koru."
                )
                reason_tr = "Yüksek gerçekçilik uyarlaması: sarsıntı yükü altında gerçek afetlerdeki ani elektrik kesintisi simüle edildi."

            # B) Unexpected Aftershock after shaking stops when player is preparing to evacuate!
            elif (
                not shaking_active
                and "SHAKING_STOPPED" in completed
                and not door_opened
                and "INJECT_AFTERSHOCK" not in fired_injects
                and elapsed >= 15.0
                and pressure >= 0.52
                and ("CHECK_HAZARDS" in completed or "GRAB_EMERGENCY_BAG" in completed)
            ):
                inject_event = "INJECT_AFTERSHOCK"
                inject_payload = {"tag": "INJECT_AFTERSHOCK", "duration_sec": 3.8, "intensity": 0.72}
                coach_message = (
                    "Dikkat, artçı sarsıntı başladı! Olduğun yerde hemen çömel ve düşebilecek eşyalardan uzak dur."
                )
                reason_tr = "Tahliye hazırlığı sırasında gerçekçi artçı sarsıntı (aftershock) enjekte edildi; refleks test ediliyor."

        else:  # Fire scenario escalations
            # A) Smoke surge if player delays extinguisher or high pressure
            if (
                not fire_extinguished
                and "INJECT_SMOKE_SURGE" not in fired_injects
                and elapsed >= 7.5
                and (real_case.get("dense_smoke") or pressure >= 0.54)
            ):
                inject_event = "INJECT_SMOKE_SURGE"
                inject_payload = {"tag": "INJECT_SMOKE_SURGE", "fog_boost": 0.045, "growth_boost": 0.015}
                coach_message = "Duman tabakası hızla aşağı iniyor! X tuşuyla sürünerek görüşünü aç ve yangına tabandan müdahale et."
                reason_tr = (
                    "Yangın büyüme dinamiği: tavan dumanı yoğunlaştı, alçak görüş ve sürünme disiplini test ediliyor."
                )

            # B) Electrical trip / blackout during fire when moving to exit
            elif (
                not blackout_active
                and "INJECT_BLACKOUT" not in fired_injects
                and elapsed >= 11.0
                and (real_case.get("blackout_risk") or pressure >= 0.65)
            ):
                inject_event = "INJECT_BLACKOUT"
                inject_payload = {"tag": "INJECT_BLACKOUT", "auto_flashlight_delay": 1.0}
                coach_message = (
                    "Yangın elektrik hattını etkiledi, ışıklar kesildi! Fenerle yeşil çıkış tabelasını takip et."
                )
                reason_tr = "Gerçek yangın dinamikleri (Kartalkaya/bina yangınları): karanlıkta duman altı tahliye koşulu oluşturuldu."

        # Guardian safety check on any generated coach message
        if coach_message:
            guard = validate_text(coach_message)
            coach_message = guard.sanitized_text

        # --- 3. S6 Soft-GMM Persona Encoder + S9/S10 AdaptiveCoPilot Hint Ladder (L0..L3) ---
        speeds = [float(p.get("speed_mps", 0.0)) for p in recent_poses]
        mean_speed = (sum(speeds) / len(speeds)) if speeds else 0.0
        error_count = int(payload.get("error_count", 0))
        persona = encode_behavioral_persona(
            mean_speed_mps=mean_speed,
            hesitation_sec=hesitation_sec,
            panic_index=panic_index,
            hazard_exposure=exposure,
            error_count=error_count,
        )
        hint_policy = compile_hint_policy(
            mean_mastery=mean_mastery,
            persona_posteriors=persona["posteriors"],
            difficulty=str(payload.get("difficulty", "standard")),
            exam_mode=bool(payload.get("exam_mode", False)),
        )
        if scenario == "fire" and hot_door_detected:
            next_step_id = "SEAL_DOOR_GAP" if not door_sealed else "SIGNAL_AT_WINDOW"
        elif scenario == "earthquake":
            eq_order = (
                ["MOVE_AWAY_FROM_WINDOW", "DROP_COVER_HOLD"]
                if shaking_active
                else ["CHECK_HAZARDS", "GRAB_EMERGENCY_BAG", "EVACUATE_EXIT"]
            )
            next_step_id = next((s for s in eq_order if s not in completed), "EVACUATE_EXIT")
        else:
            fire_order = [
                "TRIGGER_FIRE_ALARM",
                "CROUCH_BELOW_SMOKE",
                "USE_EXTINGUISHER",
                "CHECK_DOOR_TEMP",
                "EVACUATE_EXIT",
            ]
            next_step_id = next((s for s in fire_order if s not in completed), "EVACUATE_EXIT")

        seconds_since_hint = float(payload.get("seconds_since_last_hint", 99.0))
        runtime_hint = evaluate_runtime_hint(
            policy=hint_policy,
            next_step_id=next_step_id,
            hesitation_sec=hesitation_sec,
            hazard_exposure=exposure,
            seconds_since_last_hint=seconds_since_hint,
            safety_override_message=coach_message if inject_event == "COACH_CALM_INTERVENTION" else None,
        )

        return DirectorDecision(
            cognitive_state=cog_state,
            cognitive_label_tr=cog_label,
            panic_index=panic_index,
            hesitation_sec=hesitation_sec,
            hazard_exposure_score=exposure,
            difficulty_pressure=pressure,
            inject_event=inject_event,
            inject_payload=inject_payload,
            coach_message=coach_message,
            reason_tr=reason_tr,
            xai_factors=xai_factors or ["Normal seyir"],
            persona=persona,
            hint_policy=hint_policy,
            runtime_hint=runtime_hint,
        )


def evaluate_director_tick(payload: dict) -> dict:
    """Functional wrapper returning a JSON-serializable AI Director decision."""
    return AIDisasterDirector.evaluate(payload).to_dict()
