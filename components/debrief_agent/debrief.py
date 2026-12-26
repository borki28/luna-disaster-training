"""LUNA S11 Debrief Agent — ReVeRse Reflective Coaching + AFAD RAG + Optional Gemini LLM.

Generates personalized post-session / mid-session Turkish debriefing grounded in the
official AFAD PDF corpus, then passes every output through S13 Guardian for safety
and citation verification.
"""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

from components.guardian.validator import validate_debrief
from data.scripts.rag_search import CHUNKS_PATH, SCENARIO_CHUNKS_PATH, search_afad_rules, search_real_scenarios

ACTION_META = {
    "MOVE_AWAY_FROM_WINDOW": {
        "label": "Pencereden Uzaklaşma",
        "advice": "Sarsıntı başlar başlamaz cam kırılması ve devrilme riskine karşı pencereden iç duvarlara/sağlam masaya uzaklaş.",
        "rag_query": "deprem anında pencere cam kenarından uzaklaş güvenli alan",
        "reflection": "Sarsıntı başladığında odadaki en güvenli noktayı kaç saniyede belirleyebildin?",
    },
    "DROP_COVER_HOLD": {
        "label": "Çök-Kapan-Tutun",
        "advice": "Sağlam bir masanın veya koruyucu eşyanın yanında diz üstü çök, baş ve boynunu koru ve eşyaya tutun.",
        "rag_query": "deprem çök kapan tutun baş boyun koruma sağlam masa",
        "reflection": "Çök-Kapan-Tutun pozisyonuna geçerken gecikmene ne sebep oldu ve bunu nasıl hızlandırabilirsin?",
    },
    "CHECK_HAZARDS": {
        "label": "Sigorta ve Tehlike Kontrolü",
        "advice": "Sarsıntı tamamen durduktan sonra elektrik sigortasını, doğalgaz ve su vanalarını kontrol ederek ikincil yangın riskini önle.",
        "rag_query": "deprem sonrası elektrik sigorta doğalgaz vana kapatma yangın riski",
        "reflection": "Deprem sonrası tahliyeden önce elektrik/gaz kontrolünü atlamak ne tür ikincil riskler doğurur?",
    },
    "GRAB_EMERGENCY_BAG": {
        "label": "AFAD Afet Çantası",
        "advice": "Çıkış yolundaki afet ve acil durum çantasını yanına alarak ilk 72 saatlik temel ihtiyaçlarını güvenceye al.",
        "rag_query": "afet ve acil durum çantası ilk 72 saat hazırlık",
        "reflection": "Afet çantasını kolay ulaşılır bir çıkış noktasında tutmak tahliye süreni nasıl etkiler?",
    },
    "TRIGGER_FIRE_ALARM": {
        "label": "Yangın Alarmı & 112 Bildirimi",
        "advice": "Yangını fark ettiğin anda önce alarm butonuna basarak binadaki herkesi uyar ve 112'ye bildirilmesini sağla.",
        "rag_query": "yangın alarm butonu 112 acil çağrı ihbar",
        "reflection": "Müdahaleden önce yangın alarmına basmak bina tahliyesinde neden ilk adımdır?",
    },
    "CROUCH_BELOW_SMOKE": {
        "label": "Duman Altında Çömelme",
        "advice": "Sıcak ve zehirli duman yukarı yükselir; çömelerek temiz hava tabakasından nefes al ve çıkışa ilerle.",
        "rag_query": "yangın duman altında çömelerek hareket zehirli gaz tahliye",
        "reflection": "Dumanlı ortamda ayakta kalmak yerine çömelmek görüş ve solunum açısından neyi değiştirir?",
    },
    "USE_EXTINGUISHER": {
        "label": "Yangın Söndürücü (PASS)",
        "advice": "Küçük başlangıç yangınlarında PASS adımlarını uygula: Pimi çek, alevin tabanına yönelt, tetiği sık, süpür.",
        "rag_query": "yangın söndürme tüpü PASS yöntemi pimi çek alev tabanı",
        "reflection": "Söndürücüyü alevin üstüne değil tabanına yöneltmek neden kritik önem taşır?",
    },
    "CHECK_DOOR_TEMP": {
        "label": "Kapı Sıcaklığı Kontrolü",
        "advice": "Çıkış kapısını açmadan önce elinin tersiyle sıcaklığını kontrol et; aşırı sıcaksa kapıyı açma ve alternatif çıkış ara.",
        "rag_query": "yangın kapı sıcaklığı kontrolü duman sızması tahliye",
        "reflection": "Kapıyı kontrol etmeden aniden açmak koridordaki yangın ve dumanı odaya nasıl çekebilir?",
    },
    "EVACUATE_EXIT": {
        "label": "Merdivenden Güvenli Tahliye",
        "advice": "Asansörü kesinlikle kullanmadan tahliye merdivenlerinden inip güvenli toplanma alanına ulaş.",
        "rag_query": "tahliye merdiveni asansör kullanılmamalı toplanma alanı",
        "reflection": "Tahliye sırasında asansör yerine merdiven kullanmak neden hayati bir kuraldır?",
    },
    "USE_ELEVATOR": {
        "label": "Asansör Kullanmama Kuralı",
        "advice": "Deprem ve yangında asansörler elektrik kesintisi, halat arızası veya duman bacası etkisi nedeniyle ölümcül tuzaktır; daima merdiven kullan.",
        "rag_query": "deprem yangın asansör kullanılmamalı merdiven tahliye",
        "reflection": "Afet anında asansör kabininde mahsur kalmanın yaratacağı riskleri göz önüne alarak bir sonraki denemede hangi rotayı izleyeceksin?",
    },
    "HOT_DOOR_OPENED": {
        "label": "Sıcak Kapıyı Açmama (Oda İzolasyonu)",
        "advice": "Elinin tersiyle kontrol ettiğin çıkış kapısı aşırı sıcaksa koridorda yoğun duman/alev vardır; kapıyı asla açma, altını ıslak havluyla kapatıp pencereden 112'ye sinyal ver.",
        "rag_query": "yangın kapı sıcaksa açma ıslak havlu pencere yardım bekle",
        "reflection": "Çıkış kapısının aşırı sıcak olduğunu fark ettiğinde alternatif oda izolasyonu kararına nasıl geçebilirsin?",
    },
    "SEAL_DOOR_GAP": {
        "label": "Kapı Altını Islak Havluyla İzole Etme",
        "advice": "Koridor dumanlı veya kapı sıcaksa kapı altındaki boşluğu ıslak havluyla kapatarak zehirli dumanın odaya sızmasını geciktir.",
        "rag_query": "yangın kapı altı ıslak havlu duman sızması engelleme",
        "reflection": "Oda izolasyonu sırasında kapı altını kapatmak sana kurtarma ekibi gelene kadar ne kadar kritik süre kazandırır?",
    },
    "SIGNAL_AT_WINDOW": {
        "label": "Pencereden Kurtarma Sinyali Verme",
        "advice": "Tahliye yolu kapandığında balkondan atlamadan pencereden el feneri veya bez sallayarak 112 ve itfaiye ekiplerine konumunu bildir.",
        "rag_query": "yangın mahsur kalma pencereden yardım çağırma 112 itfaiye",
        "reflection": "Tahliye yolu kapalıyken panikle atlamak yerine pencereden görünür sinyal vermek neden hayati önem taşır?",
    },
}


def _clean_excerpt(text: str, max_chars: int = 210) -> str:
    clean = re.sub(r"\s+", " ", text).strip()
    if len(clean) <= max_chars:
        return clean
    return clean[: max_chars - 1].rsplit(" ", 1)[0] + "…"


def _fetch_afad_citation(query: str, scenario: str | None, chunks_path: Path) -> dict | None:
    if not chunks_path.exists():
        return None
    hits = search_afad_rules(query, top_k=5, scenario=scenario, backend="lexical", chunks_path=chunks_path)
    official = [h for h in hits if "_Sample" not in h.get("source_pdf", "")]
    chosen = official[0] if official else (hits[0] if hits else None)
    if not chosen:
        return None
    return {
        "chunk_id": chosen["chunk_id"],
        "source_pdf": chosen["source_pdf"],
        "page_start": chosen["page_start"],
        "section": chosen["section"],
        "excerpt": _clean_excerpt(chosen["text"], max_chars=210),
    }


def _optional_gemini_summary(prompt_context: dict) -> str | None:
    """Optionally polish Turkish debrief summary via Gemini API when GEMINI_API_KEY is set."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None
    model = os.environ.get("LUNA_DEBRIEF_MODEL", "gemini-3.5-flash-lite")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    prompt = (
        "Sen LUNA afet eğitim platformunun AFAD kaynaklı Türkçe koçusun. "
        "Sadece verilen oturum özetine ve AFAD alıntılarına dayanarak en fazla 3 kısa cümlelik, "
        "doğrudan ve öğretici bir Türkçe değerlendirme yaz. 'failed_or_missed_items' listesindeki her madde oyuncunun "
        "İHLAL ETTİĞİ veya EKSİK BIRAKTIĞI bir kuraldır (başarı gibi övme). Asla asansör kullanmayı veya güvensiz bir eylemi önerme.\n"
        f"Veri: {json.dumps(prompt_context, ensure_ascii=False)}"
    )
    body = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=6.5) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        text = payload["candidates"][0]["content"]["parts"][0]["text"].strip()
        return re.sub(r"\s+", " ", text) if text else None
    except (urllib.error.URLError, TimeoutError, KeyError, IndexError, ValueError):
        return None


def generate_debrief(
    score_report: dict,
    metrics: dict | None = None,
    plan: dict | None = None,
    chunks_path: Path = CHUNKS_PATH,
    use_llm: bool = True,
) -> dict:
    """Generate an AFAD-grounded, Guardian-verified ReVeRse debrief for a telemetry session."""
    scenario = score_report.get("scenario", "earthquake")
    scenario_tr = "Yangın" if scenario == "fire" else "Deprem"
    score = float(score_report.get("final_score", 0.0))
    gate_passed = bool(score_report.get("critical_error_gate_passed", True))
    penalized_errors = int(score_report.get("penalized_error_count", 0))
    completed = [a for a in score_report.get("completed_actions", []) if a != "SHAKING_STOPPED"]
    missing = list(score_report.get("missing_actions", []))
    order_violations = list(score_report.get("order_violations", []))
    time_penalties = list(score_report.get("time_penalties", []))
    critical_errors = list(score_report.get("critical_errors", []))

    # Identify priority coaching actions (critical errors -> order/time -> missing)
    issue_actions: list[tuple[str, str]] = []
    seen_ids: set[str] = set()

    for err in critical_errors:
        aid = "USE_ELEVATOR" if "asansör" in err.lower() else "EVACUATE_EXIT"
        if aid not in seen_ids:
            issue_actions.append((aid, "Kritik Hata"))
            seen_ids.add(aid)

    for msg in order_violations:
        aid = msg.split(" ")[0]
        if aid not in seen_ids:
            issue_actions.append((aid, "Sıra İhlali"))
            seen_ids.add(aid)

    for msg in time_penalties:
        aid = msg.split(" ")[0]
        if aid not in seen_ids:
            issue_actions.append((aid, "Gecikme"))
            seen_ids.add(aid)

    for aid in missing:
        if aid not in seen_ids:
            issue_actions.append((aid, "Eksik Adım"))
            seen_ids.add(aid)

    coaching_items: list[dict] = []
    allowed_chunk_ids: set[str] = set()

    for aid, category in issue_actions[:3]:
        meta = ACTION_META.get(
            aid,
            {
                "label": aid,
                "advice": "Bu adımı AFAD güvenlik sırasına uygun şekilde zamanında tamamla.",
                "rag_query": f"{scenario_tr} güvenli tahliye kuralları",
                "reflection": "Bir sonraki denemede bu adımı nasıl daha güvenli uygulayabilirsin?",
            },
        )
        cite_scenario = None if aid == "USE_ELEVATOR" else scenario
        citation = _fetch_afad_citation(meta["rag_query"], cite_scenario, chunks_path)
        if citation:
            allowed_chunk_ids.add(citation["chunk_id"])
        coaching_items.append(
            {
                "action_id": aid,
                "category": category,
                "title": meta["label"],
                "advice": meta["advice"],
                "citation": citation,
            }
        )

    # If no issues at all, still ground a positive reinforcement citation from AFAD
    extra_citations: list[dict] = []
    if not coaching_items:
        anchor_id = (
            completed[-1] if completed else ("EVACUATE_EXIT" if scenario == "earthquake" else "TRIGGER_FIRE_ALARM")
        )
        meta = ACTION_META.get(anchor_id, ACTION_META["EVACUATE_EXIT"])
        citation = _fetch_afad_citation(meta["rag_query"], scenario, chunks_path)
        if citation:
            allowed_chunk_ids.add(citation["chunk_id"])
            extra_citations.append(citation)

    # Deterministic AFAD-grounded Turkish summary
    if not gate_passed:
        base_summary = (
            f"{scenario_tr} oturumunda {penalized_errors} kritik güvenlik hatası nedeniyle baraj aşıldı "
            f"(puan: {score:.0f}/100). Öncelikle kritik hataları ortadan kaldırarak güvenli tahliye sırasını tekrar et."
        )
    elif score >= 90 and not missing and penalized_errors == 0:
        base_summary = (
            f"{scenario_tr} senaryosunu {score:.0f}/100 puanla güvenli biçimde tamamladın. "
            f"Tüm temel AFAD adımlarını doğru sırada uygulayarak kontrollü tahliye sağladın."
        )
    else:
        top_titles = ", ".join(item["title"] for item in coaching_items[:2]) or "tahliye adımları"
        base_summary = (
            f"{scenario_tr} oturumunda {score:.0f}/100 puan aldın ve {len(completed)} adımı tamamladın. "
            f"Geliştirilmesi gereken öncelikli alanlar: {top_titles}."
        )

    generation_mode = "afad_rag_deterministic"
    summary_text = base_summary
    if use_llm:
        llm_text = _optional_gemini_summary(
            {
                "scenario": scenario_tr,
                "score": score,
                "critical_gate_passed": gate_passed,
                "completed_count": len(completed),
                "failed_or_missed_items": [
                    {"category": i["category"], "violated_or_missed_rule": i["title"]} for i in coaching_items
                ],
            }
        )
        if llm_text:
            summary_text = llm_text
            generation_mode = "gemini_llm_rag"

    # ReVeRse Reflective Question
    if coaching_items:
        first_aid = coaching_items[0]["action_id"]
        reflective_question = ACTION_META.get(first_aid, {}).get(
            "reflection",
            "Bir sonraki denemede en çok zorlandığın adımı daha hızlı nasıl tamamlayabilirsin?",
        )
    else:
        reflective_question = (
            "Gerçek bir afet anında panik veya karanlık koşullarında bu doğru sırayı korumak için "
            "evinde hangi ön hazırlığı yapabilirsin?"
        )

    # Next focus text from adaptive plan
    next_focus_text = ""
    if plan and plan.get("focus"):
        focus_action = plan["focus"].get("action", "")
        focus_label = ACTION_META.get(focus_action, {}).get("label", focus_action)
        next_focus_text = f"Önerilen sıradaki odak: {focus_label} becerisini tekrar pekiştir."
    elif metrics and metrics.get("first_action_sec") is not None:
        next_focus_text = (
            f"İlk tepki süren {metrics['first_action_sec']} sn ölçüldü; bir sonraki turda tepki hızını koru."
        )

    # Behavioral psychology summary derived from live pose telemetry
    behavioral_profile = None
    if metrics:
        panic_idx = float(metrics.get("panic_jitter_index", 0.0) or 0.0)
        hesit = metrics.get("hesitation_sec")
        exposure = float(metrics.get("hazard_exposure_sec", 0.0) or 0.0)
        label_tr = metrics.get("behavioral_profile_tr") or "Soğukkanlı & Kontrollü Tepki"
        stability_pct = int(round((1.0 - min(1.0, panic_idx)) * 100))
        behavioral_profile = {
            "label_tr": label_tr,
            "stability_pct": stability_pct,
            "hesitation_sec": hesit,
            "hazard_exposure_sec": exposure,
            "summary_tr": (
                f"Davranışsal profil: {label_tr}. "
                f"Stres altında yön/hareket istikrarı %{stability_pct}, "
                f"korumasız tehlike maruziyeti {exposure:.1f} sn"
                + (f", ilk tepki gecikmesi {hesit:.1f} sn." if hesit is not None else ".")
            ),
        }

    # Real-life survivor parallel from Demir's verified 18-case corpus (real_scenarios RAG)
    real_life_parallel = None
    played_case = score_report.get("real_case") if isinstance(score_report.get("real_case"), dict) else None
    if played_case:
        real_life_parallel = {
            "scenario_id": played_case.get("scenario_id"),
            "event_name": played_case.get("event_name", ""),
            "event_date": played_case.get("event_date", ""),
            "location": played_case.get("location", ""),
            "narrator": played_case.get("narrator", ""),
            "publisher": played_case.get("publisher", ""),
            "source_url": played_case.get("source_url", ""),
            "excerpt": _clean_excerpt(played_case.get("summary", "") or played_case.get("quote", ""), max_chars=240),
        }
    elif SCENARIO_CHUNKS_PATH.exists():
        parallel_query = (
            coaching_items[0]["title"] + " " + coaching_items[0]["advice"]
            if coaching_items
            else f"{scenario_tr} çök kapan tutun güvenli tahliye"
        )
        real_hits = search_real_scenarios(parallel_query, top_k=1, scenario=scenario, backend="lexical")
        if real_hits:
            rh = real_hits[0]
            real_life_parallel = {
                "scenario_id": rh.get("scenario_id"),
                "event_name": rh.get("event_name", ""),
                "event_date": rh.get("event_date", ""),
                "location": rh.get("location", ""),
                "narrator": rh.get("narrator", ""),
                "publisher": rh.get("source_publisher", ""),
                "source_url": rh.get("source_url", ""),
                "excerpt": _clean_excerpt(rh.get("text", ""), max_chars=240),
            }

    raw_debrief = {
        "component": "S11 Debrief Agent (ReVeRse + AFAD RAG)",
        "generation_mode": generation_mode,
        "summary_text": summary_text,
        "behavioral_profile": behavioral_profile,
        "coaching_items": coaching_items,
        "reflective_question": reflective_question,
        "next_focus_text": next_focus_text,
        "real_life_parallel": real_life_parallel,
        "citations": extra_citations,
    }

    # Always pass through S13 Guardian before returning!
    return validate_debrief(raw_debrief, score_report, allowed_chunk_ids=allowed_chunk_ids)
