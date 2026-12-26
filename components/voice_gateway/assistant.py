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


def _optional_gemini_voice_reply(transcript: str, state: dict, citations: list[dict]) -> str | None:
    """Synthesize a concise, AFAD-grounded Turkish voice answer via Gemini when GEMINI_API_KEY is set."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key or not citations:
        return None
    model = os.environ.get("LUNA_VOICE_MODEL", "gemini-3.5-flash-lite")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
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
    """Process a Turkish spoken transcript and return TTS speech, action, and AFAD citations."""
    t0 = time.perf_counter()
    state = state or {}
    scenario = state.get("scenario", "earthquake")
    norm = normalize_turkish_speech(transcript)

    if not norm:
        return {
            "intent": "empty",
            "speech_text": "Seni duyamadım. Tekrar konuşabilir veya ipucu isteyebilirsin.",
            "client_action": None,
            "citations": [],
            "latency_ms": round((time.perf_counter() - t0) * 1000, 1),
        }

    # 1. Stop speaking command
    if any(k in norm for k in ("sus", "sessiz", "konusma", "konuşma", "durdur")):
        return {
            "intent": "command_stop_speech",
            "speech_text": "",
            "client_action": "stop_speech",
            "citations": [],
            "latency_ms": round((time.perf_counter() - t0) * 1000, 1),
        }

    # 2. Scenario switch commands
    if ("yangın" in norm or "yangin" in norm) and any(
        k in norm for k in ("başlat", "baslat", "geç", "gec", "aç", "ac", "senaryo")
    ):
        return {
            "intent": "command_scenario_fire",
            "speech_text": "Yangın senaryosu başlatılıyor. Önce yangın alarmına bas, sonra duman altında çömel.",
            "client_action": "scenario:fire",
            "citations": [],
            "latency_ms": round((time.perf_counter() - t0) * 1000, 1),
        }
    if "deprem" in norm and any(k in norm for k in ("başlat", "baslat", "geç", "gec", "aç", "ac", "senaryo")):
        return {
            "intent": "command_scenario_earthquake",
            "speech_text": "Deprem senaryosu başlatılıyor. Pencereden uzaklaş ve sağlam masanın yanında Çök, Kapan, Tutun uygula.",
            "client_action": "scenario:earthquake",
            "citations": [],
            "latency_ms": round((time.perf_counter() - t0) * 1000, 1),
        }

    # 3. Posture & report commands
    if any(k in norm for k in ("çömel", "comel", "eğil", "egil")):
        return {
            "intent": "command_crouch",
            "speech_text": "Çömelme pozisyonuna geçildi.",
            "client_action": "crouch",
            "citations": [],
            "latency_ms": round((time.perf_counter() - t0) * 1000, 1),
        }
    if any(k in norm for k in ("ayağa kalk", "ayaga kalk", "kalk")):
        return {
            "intent": "command_stand",
            "speech_text": "Ayağa kalkıldı.",
            "client_action": "stand",
            "citations": [],
            "latency_ms": round((time.perf_counter() - t0) * 1000, 1),
        }
    if any(k in norm for k in ("rapor", "puanım", "puanim", "sonuç", "sonuc")):
        return {
            "intent": "command_report",
            "speech_text": "Oturum raporunu açıyorum.",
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
        )
    ):
        fsm_state = "contextual_fsm"
        if state.get("completed"):
            speech = "Tahliyeyi tamamladın. Raporu açarak performans özetini inceleyebilirsin."
        elif state.get("aftershock_active"):
            fsm_state = "crisis_override"
            speech = "Artçı sarsıntı sürüyor! Hemen C tuşuyla çömel, başını koru ve sarsıntı bitene kadar sabit kal."
        elif state.get("hot_door_detected") and not state.get("door_sealed"):
            fsm_state = "crisis_override"
            speech = "Çıkış kapısı aşırı sıcak, kesinlikle açma! Kapı altını E tuşuyla ıslak havluyla kapatıp pencereden yardım sinyali ver."
        elif state.get("hot_door_detected") and state.get("door_sealed"):
            fsm_state = "crisis_override"
            speech = "Kapı altı ıslak havluyla izole edildi. Şimdi kuzeydeki pencereye yaklaşıp E tuşuyla 112 ve itfaiyeye sinyal ver."
        elif state.get("door_opened"):
            speech = "Çıkış kapısı açık. Asansörü kullanmadan sağdaki tahliye merdivenlerinden yeşil alana in."
        else:
            step = _next_step_for_state(state)
            speech = STEP_SPEECH.get(step, "Güvenli tahliye adımlarını takip et.")
            if state.get("blackout_active") and not state.get("flashlight_on"):
                speech = f"Elektrik kesik — önce F ile el fenerini aç. {speech}"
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

    # 4B. Real-life survivor case queries (Demir's 18 verified real-life scenarios)
    if SCENARIO_CHUNKS_PATH.exists() and any(
        k in norm
        for k in (
            "gerçek vaka",
            "gercek vaka",
            "gerçek olay",
            "gercek olay",
            "6 şubat",
            "6 subat",
            "kartalkaya",
            "gayrettepe",
            "gölcük",
            "golcuk",
            "örnek olay",
            "ornek olay",
            "kurtulan",
        )
    ):
        real_hits = search_real_scenarios(transcript, top_k=2, scenario=None, backend="lexical")
        if real_hits:
            top = real_hits[0]
            narrator = top.get("narrator", "Görgü tanığı")
            event_name = top.get("event_name", "Gerçek afet vakası")
            snippet = _extract_clean_snippet(top.get("text", ""), max_chars=210)
            speech = f"Gerçek vaka örneği — {event_name}, {narrator}: {snippet}"
            cites = [
                {
                    "chunk_id": top["chunk_id"],
                    "source_pdf": f"{event_name} ({top.get('source_publisher', 'Doğrulanmış Kaynak')})",
                    "page_start": 1,
                    "section": narrator,
                    "snippet": snippet,
                }
            ]
            return _guarded_response("real_life_case_qa", speech, None, cites, t0, fsm_state="real_life_case_rag")

    # 5. Critical AFAD safety guardrails + RAG grounding
    for keywords, direct_answer, rule_scenario, rag_query in SAFETY_RULES:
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
        llm_speech = _optional_gemini_voice_reply(transcript, state, citations)
        if llm_speech:
            speech = llm_speech
            gen_mode = "gemini_fsm_hybrid"
            fsm_state = "hybrid_fsm_llm"
        else:
            speech = f"AFAD rehberine göre: {citations[0]['snippet']}"
    else:
        step = _next_step_for_state(state)
        speech = STEP_SPEECH.get(step, "Şu anki senaryoda sakin kal ve güvenli tahliye adımlarını izle.")

    return _guarded_response("afad_rag_qa", speech, None, citations, t0, fsm_state=fsm_state, generation_mode=gen_mode)
