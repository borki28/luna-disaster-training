"""AFAD-grounded Turkish Voice Training Assistant & Intent Router (S12 Voice Gateway)."""

from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

from components.guardian.validator import validate_text
from components.voice_gateway.asr import normalize_turkish_speech
from data.scripts.rag_search import CHUNKS_PATH, SCENARIO_CHUNKS_PATH, search_afad_rules, search_real_scenarios

STEP_SPEECH = {
    "MOVE_AWAY_FROM_WINDOW": "Önce pencere camından uzaklaş ve odanın içindeki sağlam ahşap masaya doğru ilerle.",
    "DROP_COVER_HOLD": "Sağlam masanın yanına yaklaş, E tuşuyla veya çömelerek Çök, Kapan, Tutun pozisyonu al.",
    "SHAKING_STOPPED": "Sarsıntı sürüyor. Güvenli pozisyonda kal ve sarsıntının tamamen durmasını bekle.",
    "CHECK_HAZARDS": "Sarsıntı durdu. Kitaplığın yanındaki elektrik sigorta kutusuna yaklaşıp E tuşuyla kontrol et.",
    "GRAB_EMERGENCY_BAG": "Kapı yanındaki kırmızı AFAD afet çantasını E tuşuyla al.",
    "TRIGGER_FIRE_ALARM": "Önce kapının sağındaki kırmızı yangın alarm butonuna yaklaşıp E tuşuyla alarmı çal.",
    "CROUCH_BELOW_SMOKE": "Duman yukarıda birikir. C tuşuyla çömelerek duman tabakasının altında ilerle.",
    "USE_EXTINGUISHER": "Yangın söndürme tüpüne yaklaş ve E tuşuyla PASS yöntemini uygula: pimi çek, alevin tabanına yönelt ve süpür.",
    "CHECK_DOOR_TEMP": "Çıkış kapısına yaklaşıp E tuşuyla kapı yüzeyinin sıcaklığını kontrol et.",
    "EVACUATE_EXIT": "Çıkış kapısını aç, asansörü kesinlikle kullanma ve sağdaki tahliye merdivenlerinden yeşil toplanma alanına in.",
}

STEP_SPEECH_EN = {
    "MOVE_AWAY_FROM_WINDOW": "First, move away from the glass window and head toward the sturdy wooden desk.",
    "DROP_COVER_HOLD": "Get beside the sturdy desk and press E or crouch to perform Drop, Cover, and Hold On.",
    "SHAKING_STOPPED": "Shaking is still active. Stay protected and wait until the tremor completely stops.",
    "CHECK_HAZARDS": "The shaking has stopped. Approach the electrical breaker panel near the bookshelf and press E to shut it off.",
    "GRAB_EMERGENCY_BAG": "Grab the red AFAD emergency kit next to the door with E.",
    "TRIGGER_FIRE_ALARM": "First, approach the red fire alarm pull-station on the right of the door and press E.",
    "CROUCH_BELOW_SMOKE": "Hot smoke rises to the ceiling. Press C to crouch or X to crawl below the smoke layer.",
    "USE_EXTINGUISHER": "Approach the fire extinguisher and press E to apply PASS: Pull the pin, Aim at the base, Squeeze, and Sweep.",
    "CHECK_DOOR_TEMP": "Approach the exit door and press E to check the door surface temperature before opening.",
    "EVACUATE_EXIT": "Open the exit door, never use the elevator, and take the evacuation stairs on the right down to the green assembly zone.",
}

SCENARIO_ORDER = {
    "earthquake": [
        "MOVE_AWAY_FROM_WINDOW",
        "DROP_COVER_HOLD",
        "SHAKING_STOPPED",
        "CHECK_HAZARDS",
        "GRAB_EMERGENCY_BAG",
        "EVACUATE_EXIT",
    ],
    "fire": [
        "TRIGGER_FIRE_ALARM",
        "CROUCH_BELOW_SMOKE",
        "USE_EXTINGUISHER",
        "CHECK_DOOR_TEMP",
        "EVACUATE_EXIT",
    ],
}

SAFETY_RULES = [
    (
        ("asansör", "asansor", "asansöre", "asansore"),
        "Afet sırasında asansör kesinlikle kullanılmaz. Elektrik kesilebilir veya kabin sıkışabilir; her zaman tahliye merdivenlerini kullan.",
        None,
        "tahliye sırasında asansör kullanılmamalı merdiven",
    ),
    (
        ("pencere", "cam", "balkon", "atla"),
        "Pencere kenarlarından, camlardan ve balkonlardan uzak dur. Sarsıntı sırasında balkona çıkma ve kesinlikle atlama; sağlam bir eşyanın yanında Çök, Kapan, Tutun uygula.",
        "earthquake",
        "deprem anında pencere cam balkon uzak dur çök kapan tutun",
    ),
    (
        ("pass", "tüp", "tup", "söndürücü", "sondurucu", "söndür", "sondur"),
        "Başlangıç yangınında PASS yöntemini uygula: Pimi çek, hortumu alevin tabanına yönelt, tetiği sık ve sağa sola süpürerek söndür.",
        "fire",
        "yangın söndürme tüpü PASS yöntemi pimi çek alev tabanı",
    ),
    (
        ("duman", "nefes", "zehirlen"),
        "Yangında sıcak duman tavana yükselir. Zemin seviyesinde temiz hava kalır; hemen çömelerek veya sürünerek dumanın altından çıkışa ilerle.",
        "fire",
        "yangın duman altında çömelerek hareket tahliye",
    ),
    (
        ("çanta", "canta", "72 saat", "ilk yardım", "malzeme"),
        "AFAD afet çantasında su, bozulmayan gıda, ilk yardım malzemeleri, el feneri, pil, düdük ve önemli belgelerin kopyaları bulunmalıdır.",
        "earthquake",
        "afet ve acil durum çantası ilk 72 saat su fener düdük",
    ),
    (
        ("elektrik", "karanlık", "karanlik", "fener", "ışık", "isik"),
        "Elektrik kesildiğinde panik yapma; F tuşuyla el fenerini aç, açık alev/çakmak kesinlikle kullanma ve yeşil çıkış tabelasına yönel.",
        None,
        "deprem elektrik kesintisi el feneri açık alev kullanma",
    ),
    (
        ("artçı", "artci", "tekrar sarsıntı", "tekrar sallan"),
        "Artçı sarsıntı başladığında hemen olduğun yerde çömelip başını ve boynunu koru; hasarlı duvarlardan ve düşebilecek eşyalardan uzak dur.",
        "earthquake",
        "artçı sarsıntı deprem sonrası korunma çök kapan tutun",
    ),
]

SAFETY_RULES_EN = [
    (
        ("elevator", "lift", "asansör", "asansor"),
        "Never use an elevator during an earthquake or fire. Power may fail or the cabin can jam; always evacuate via the stairs.",
        None,
        "tahliye sırasında asansör kullanılmamalı merdiven",
    ),
    (
        ("window", "glass", "balcony", "jump", "pencere", "balkon"),
        "Stay away from windows, glass, and balconies. Never jump or run onto a balcony; perform Drop, Cover, and Hold On beside sturdy furniture.",
        "earthquake",
        "deprem anında pencere cam balkon uzak dur çök kapan tutun",
    ),
    (
        ("pass", "extinguisher", "fire", "put out", "tüp", "söndürücü"),
        "For an early-stage fire, apply the PASS method: Pull the pin, Aim at the base of the flames, Squeeze the handle, and Sweep side to side.",
        "fire",
        "yangın söndürme tüpü PASS yöntemi pimi çek alev tabanı",
    ),
    (
        ("smoke", "breathe", "crawl", "duman"),
        "Hot toxic smoke rises to the ceiling while cleaner air stays near the floor. Immediately crouch or crawl low toward the exit.",
        "fire",
        "yangın duman altında çömelerek hareket tahliye",
    ),
    (
        ("bag", "kit", "72 hour", "first aid", "çanta", "canta"),
        "An AFAD 72-hour emergency kit should include water, non-perishable food, first-aid supplies, a flashlight, batteries, a whistle, and copies of IDs.",
        "earthquake",
        "afet ve acil durum çantası ilk 72 saat su fener düdük",
    ),
    (
        ("blackout", "dark", "flashlight", "power", "elektrik", "fener"),
        "Stay calm during a power blackout. Press F to turn on your flashlight, never use open flames, and follow the green exit sign.",
        None,
        "deprem elektrik kesintisi el feneri açık alev kullanma",
    ),
    (
        ("aftershock", "shaking", "artçı", "artci"),
        "When an aftershock hits, immediately crouch where you are to protect your head and neck, away from damaged walls or falling items.",
        "earthquake",
        "artçı sarsıntı deprem sonrası korunma çök kapan tutun",
    ),
]


def _optional_gemini_voice_reply(transcript: str, state: dict, citations: list[dict], lang: str = "tr") -> str | None:
    """Synthesize a concise, AFAD-grounded voice answer via Gemini when GEMINI_API_KEY is set."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key or not citations:
        return None
    model = os.environ.get("LUNA_VOICE_MODEL", "gemini-3.5-flash-lite")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    if lang == "en":
        prompt = (
            "You are LUNA's AFAD-grounded live disaster training voice coach. "
            "Based strictly on the provided AFAD excerpts and the trainee's current state, respond in at most 2 short, calm English sentences. "
            "Never suggest using elevators, balconies, jumping, or any unsafe action.\n"
            f"Question: {transcript}\n"
            f"State: {json.dumps(state, ensure_ascii=False)}\n"
            f"AFAD Sources: {json.dumps([c['snippet'] for c in citations[:2]], ensure_ascii=False)}"
        )
    else:
        prompt = (
            "Sen LUNA afet eğitim simülasyonunun AFAD kaynaklı canlı sesli koçusun. "
            "Yalnızca verilen AFAD alıntılarına ve oyuncunun anlık durumuna dayanarak en fazla 2 kısa, net Türkçe cümleyle yanıt ver. "
            "Asla asansör, balkon, atlama veya güvensiz eylem önerme.\n"
            f"Soru: {transcript}\n"
            f"Durum: {json.dumps(state, ensure_ascii=False)}\n"
            f"AFAD Kaynakları: {json.dumps([c['snippet'] for c in citations[:2]], ensure_ascii=False)}"
        )
    body = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=6.0) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        text = payload["candidates"][0]["content"]["parts"][0]["text"].strip()
        return re.sub(r"\s+", " ", text) if text else None
    except (urllib.error.URLError, TimeoutError, KeyError, IndexError, ValueError):
        return None


def _extract_clean_snippet(text: str, max_chars: int = 240) -> str:
    clean = re.sub(r"\s+", " ", text).strip()
    if len(clean) <= max_chars:
        return clean
    sentences = re.split(r"(?<=[.!?])\s+", clean)
    out = ""
    for sent in sentences:
        if len(out) + len(sent) + 1 <= max_chars:
            out = f"{out} {sent}".strip()
        else:
            break
    if out:
        return out
    return clean[: max_chars - 1].rsplit(" ", 1)[0] + "."


def _next_step_for_state(state: dict) -> str | None:
    scenario = state.get("scenario", "earthquake")
    done = set(state.get("completed_actions", []))
    shaking_active = bool(state.get("shaking_active", scenario == "earthquake"))
    for step_id in SCENARIO_ORDER.get(scenario, []):
        if step_id in done:
            continue
        if scenario == "earthquake" and not shaking_active and step_id in ("MOVE_AWAY_FROM_WINDOW", "DROP_COVER_HOLD"):
            continue
        return step_id
    return None


def _rag_citations(query: str, scenario: str | None, chunks_path: Path = CHUNKS_PATH) -> list[dict]:
    if not chunks_path.exists():
        return []
    hits = search_afad_rules(query, top_k=6, scenario=scenario, backend="lexical", chunks_path=chunks_path)
    official = [h for h in hits if "_Sample" not in h.get("source_pdf", "")]
    chosen = official[:2] if official else hits[:2]
    return [
        {
            "chunk_id": h["chunk_id"],
            "source_pdf": h["source_pdf"],
            "page_start": h["page_start"],
            "section": h["section"],
            "snippet": _extract_clean_snippet(h["text"], max_chars=210),
        }
        for h in chosen
    ]


def _guarded_response(
    intent: str,
    speech_text: str,
    client_action: str | None,
    citations: list[dict],
    t0: float,
    fsm_state: str = "deterministic_rag",
    generation_mode: str = "afad_rag_deterministic",
) -> dict:
    allowed = {c["chunk_id"] for c in citations if c.get("chunk_id")}
    guard = validate_text(speech_text, citations=citations, allowed_chunk_ids=allowed) if speech_text else None
    return {
        "intent": intent,
        "fsm_state": fsm_state,
        "generation_mode": generation_mode,
        "speech_text": guard.sanitized_text if guard else speech_text,
        "client_action": client_action,
        "citations": citations,
        "guardian": guard.to_dict()
        if guard
        else {"passed": True, "status": "VERIFIED", "checks_run": [], "violations": [], "grounded_citation_count": 0},
        "latency_ms": round((time.perf_counter() - t0) * 1000, 1),
    }


def handle_voice_query(
    transcript: str,
    state: dict | None = None,
    chunks_path: Path = CHUNKS_PATH,
) -> dict:
    """Process a spoken transcript (TR or EN) and return TTS speech, action, and AFAD citations."""
    t0 = time.perf_counter()
    state = state or {}
    lang = "en" if str(state.get("lang", "tr")).lower().startswith("en") else "tr"
    en = lang == "en"
    scenario = state.get("scenario", "earthquake")
    norm = normalize_turkish_speech(transcript)

    if not norm:
        return {
            "intent": "empty",
            "speech_text": (
                "I didn't catch that. Please speak again or ask for a hint."
                if en
                else "Seni duyamadım. Tekrar konuşabilir veya ipucu isteyebilirsin."
            ),
            "client_action": None,
            "citations": [],
            "latency_ms": round((time.perf_counter() - t0) * 1000, 1),
        }

    # 1. Stop speaking command
    if any(k in norm for k in ("sus", "sessiz", "konusma", "konuşma", "durdur", "stop", "quiet", "mute")):
        return {
            "intent": "command_stop_speech",
            "speech_text": "",
            "client_action": "stop_speech",
            "citations": [],
            "latency_ms": round((time.perf_counter() - t0) * 1000, 1),
        }

    # 2. Scenario switch commands
    if any(k in norm for k in ("yangın", "yangin", "fire")) and any(
        k in norm for k in ("başlat", "baslat", "geç", "gec", "aç", "ac", "senaryo", "start", "switch", "scenario")
    ):
        return {
            "intent": "command_scenario_fire",
            "speech_text": (
                "Starting fire scenario. Pull the fire alarm first, then crouch below the smoke layer."
                if en
                else "Yangın senaryosu başlatılıyor. Önce yangın alarmına bas, sonra duman altında çömel."
            ),
            "client_action": "scenario:fire",
            "citations": [],
            "latency_ms": round((time.perf_counter() - t0) * 1000, 1),
        }
    if any(k in norm for k in ("deprem", "earthquake")) and any(
        k in norm for k in ("başlat", "baslat", "geç", "gec", "aç", "ac", "senaryo", "start", "switch", "scenario")
    ):
        return {
            "intent": "command_scenario_earthquake",
            "speech_text": (
                "Starting earthquake scenario. Move away from the window and perform Drop, Cover, and Hold On beside the desk."
                if en
                else "Deprem senaryosu başlatılıyor. Pencereden uzaklaş ve sağlam masanın yanında Çök, Kapan, Tutun uygula."
            ),
            "client_action": "scenario:earthquake",
            "citations": [],
            "latency_ms": round((time.perf_counter() - t0) * 1000, 1),
        }

    # 3. Posture & report commands
    if any(k in norm for k in ("çömel", "comel", "eğil", "egil", "crouch", "duck")):
        return {
            "intent": "command_crouch",
            "speech_text": "Switched to crouch posture." if en else "Çömelme pozisyonuna geçildi.",
            "client_action": "crouch",
            "citations": [],
            "latency_ms": round((time.perf_counter() - t0) * 1000, 1),
        }
    if any(k in norm for k in ("ayağa kalk", "ayaga kalk", "kalk", "stand up")):
        return {
            "intent": "command_stand",
            "speech_text": "Standing up." if en else "Ayağa kalkıldı.",
            "client_action": "stand",
            "citations": [],
            "latency_ms": round((time.perf_counter() - t0) * 1000, 1),
        }
    if any(k in norm for k in ("rapor", "puanım", "puanim", "sonuç", "sonuc", "report", "score")):
        return {
            "intent": "command_report",
            "speech_text": "Opening your session report." if en else "Oturum raporunu açıyorum.",
            "client_action": "report",
            "citations": [],
            "latency_ms": round((time.perf_counter() - t0) * 1000, 1),
        }

    # 4. Contextual next-step / hint request (Hybrid FSM-LLM: hard crisis override first)
    if any(
        k in norm
        for k in (
            "ne yapmalıyım",
            "ne yapmaliyim",
            "ne yapayım",
            "ne yapayim",
            "ipucu",
            "yardım",
            "yardim",
            "sıradaki",
            "siradaki",
            "what should i do",
            "what do i do",
            "hint",
            "help",
            "next step",
        )
    ):
        fsm_state = "contextual_fsm"
        if state.get("completed"):
            speech = (
                "You have completed the evacuation. Open the report to review your performance summary."
                if en
                else "Tahliyeyi tamamladın. Raporu açarak performans özetini inceleyebilirsin."
            )
        elif state.get("aftershock_active"):
            fsm_state = "crisis_override"
            speech = (
                "Aftershock active! Immediately crouch with C, protect your head, and stay still until shaking stops."
                if en
                else "Artçı sarsıntı sürüyor! Hemen C tuşuyla çömel, başını koru ve sarsıntı bitene kadar sabit kal."
            )
        elif state.get("hot_door_detected") and not state.get("door_sealed"):
            fsm_state = "crisis_override"
            speech = (
                "The exit door is extremely hot — do NOT open it! Seal the door gap with a wet towel using E and signal from the window."
                if en
                else "Çıkış kapısı aşırı sıcak, kesinlikle açma! Kapı altını E tuşuyla ıslak havluyla kapatıp pencereden yardım sinyali ver."
            )
        elif state.get("hot_door_detected") and state.get("door_sealed"):
            fsm_state = "crisis_override"
            speech = (
                "Door gap sealed with a wet towel. Now approach the north window and press E to signal emergency responders."
                if en
                else "Kapı altı ıslak havluyla izole edildi. Şimdi kuzeydeki pencereye yaklaşıp E tuşuyla 112 ve itfaiyeye sinyal ver."
            )
        elif state.get("door_opened"):
            speech = (
                "Exit door is open. Avoid the elevator and walk down the evacuation stairs on the right to the green assembly zone."
                if en
                else "Çıkış kapısı açık. Asansörü kullanmadan sağdaki tahliye merdivenlerinden yeşil alana in."
            )
        else:
            step = _next_step_for_state(state)
            step_map = STEP_SPEECH_EN if en else STEP_SPEECH
            speech = step_map.get(
                step,
                "Follow the safe AFAD evacuation steps calmly." if en else "Güvenli tahliye adımlarını takip et.",
            )
            if state.get("blackout_active") and not state.get("flashlight_on"):
                prefix = "Power is out — press F to turn on your flashlight first. " if en else "Elektrik kesik — önce F ile el fenerini aç. "
                speech = f"{prefix}{speech}"
        citations = _rag_citations(speech, scenario=scenario, chunks_path=chunks_path)
        return _guarded_response(
            "contextual_hint",
            speech,
            "hint",
            citations,
            t0,
            fsm_state=fsm_state,
            generation_mode="fsm_deterministic",
        )

    # 4B. Real-life survivor case queries
    if SCENARIO_CHUNKS_PATH.exists() and any(
        k in norm
        for k in (
            "gerçek vaka",
            "gercek vaka",
            "gerçek olay",
            "gercek olay",
            "6 şubat",
            "6 subat",
            "feb 6",
            "february 6",
            "real case",
            "survivor",
            "kartalkaya",
            "gayrettepe",
            "gölcük",
            "golcuk",
            "örnek olay",
            "ornek olay",
            "kurtulan",
        )
    ):
        q_lookup = "6 Şubat deprem" if en and any(k in norm for k in ("feb 6", "february 6")) else transcript
        real_hits = search_real_scenarios(q_lookup, top_k=2, scenario=None, backend="lexical")
        if real_hits:
            top = real_hits[0]
            narrator = top.get("narrator", "Survivor")
            event_name = top.get("event_name", "Verified disaster case")
            snippet = _extract_clean_snippet(top.get("text", ""), max_chars=210)
            if en:
                speech = (
                    f"Real-life case from our verified AFAD archive: {event_name} ({narrator}). "
                    "During the tremor, staying away from windows and taking cover beside sturdy furniture prevented severe injury — never rush to stairs while shaking continues."
                )
            else:
                speech = f"Gerçek vaka örneği — {event_name}, {narrator}: {snippet}"
            cites = [
                {
                    "chunk_id": top["chunk_id"],
                    "source_pdf": f"{event_name} ({top.get('source_publisher', 'Verified Source')})",
                    "page_start": 1,
                    "section": narrator,
                    "snippet": snippet,
                }
            ]
            return _guarded_response("real_life_case_qa", speech, None, cites, t0, fsm_state="real_life_case_rag")

    # 5. Critical AFAD safety guardrails + RAG grounding
    rules = SAFETY_RULES_EN if en else SAFETY_RULES
    for keywords, direct_answer, rule_scenario, rag_query in rules:
        if any(k in norm for k in keywords):
            citations = _rag_citations(rag_query, scenario=rule_scenario, chunks_path=chunks_path)
            return _guarded_response("afad_safety_qa", direct_answer, None, citations, t0, fsm_state="safety_guardrail")

    # 6. General AFAD RAG Q&A fallback (Hybrid FSM-LLM when GEMINI_API_KEY is configured)
    citations = _rag_citations(
        transcript, scenario=scenario if scenario in ("earthquake", "fire") else None, chunks_path=chunks_path
    )
    if not citations:
        citations = _rag_citations(transcript, scenario=None, chunks_path=chunks_path)

    gen_mode = "afad_rag_deterministic"
    fsm_state = "deterministic_rag"
    if citations:
        llm_speech = _optional_gemini_voice_reply(transcript, state, citations, lang=lang)
        if llm_speech:
            speech = llm_speech
            gen_mode = "gemini_fsm_hybrid"
            fsm_state = "hybrid_fsm_llm"
        elif en:
            step = _next_step_for_state(state)
            speech = STEP_SPEECH_EN.get(
                step,
                "According to official AFAD guidelines: stay calm, protect yourself from immediate hazards, and evacuate via stairs once safe.",
            )
        else:
            speech = f"AFAD rehberine göre: {citations[0]['snippet']}"
    else:
        step = _next_step_for_state(state)
        step_map = STEP_SPEECH_EN if en else STEP_SPEECH
        speech = step_map.get(
            step,
            "Stay calm and follow the safe evacuation steps for the current scenario."
            if en
            else "Şu anki senaryoda sakin kal ve güvenli tahliye adımlarını izle.",
        )

    return _guarded_response("afad_rag_qa", speech, None, citations, t0, fsm_state=fsm_state, generation_mode=gen_mode)
