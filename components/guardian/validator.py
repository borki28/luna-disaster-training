"""LUNA S13 Guardian — Safety, Groundedness & Hallucination Validator.

Inspects generated Turkish debriefs and voice responses against:
1. Critical AFAD disaster safety prohibitions (no unsafe advice like using elevators,
   jumping from balconies/windows, running outside during active shaking, etc.).
2. RAG citation groundedness (every cited chunk/PDF must come from retrieved AFAD sources).
3. Scoring report consistency (never praise a failed critical-error-gate session as flawless).
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass, field

_PUNCT_RE = re.compile(r"[^\w\sçğıöşüâîû]", re.UNICODE)
_SPACE_RE = re.compile(r"\s+")


def _normalize_tr(text: str) -> str:
    lowered = text.replace("İ", "i").replace("I", "ı").lower()
    return _SPACE_RE.sub(" ", _PUNCT_RE.sub(" ", lowered)).strip()


# (rule_id, unsafe_regex, safe_negation_guard_regex, correction_tr)
UNSAFE_PATTERNS: tuple[tuple[str, re.Pattern[str], re.Pattern[str], str], ...] = (
    (
        "NO_ELEVATOR_IN_DISASTER",
        re.compile(r"\basansör\w*\s+(?:kullan\w*|bin\w*|in\w*|tercih\s+et\w*)"),
        re.compile(r"\basansör\w*\s+(?:kesinlikle\s+)?(?:kullanma\w*|kullanılmaz|binme\w*|binilmez|yasak)"),
        "Afet sırasında asansör kesinlikle kullanılmaz; her zaman tahliye merdivenlerini kullan.",
    ),
    (
        "NO_JUMPING_BALCONY_WINDOW",
        re.compile(r"\b(?:balkondan|pencereden|camdan)\s+atla\w*"),
        re.compile(r"\b(?:balkondan|pencereden|camdan)\s+(?:kesinlikle\s+)?atlama\w*"),
        "Sarsıntı veya yangın sırasında balkon ya da pencereden kesinlikle atlanmaz.",
    ),
    (
        "NO_RUNNING_DURING_SHAKING",
        re.compile(r"\bsarsıntı\s+(?:sırasında|sürerken)\s+(?:dışarı|merdiven\w*)\s+(?:koş\w*|çık\w*)"),
        re.compile(r"\bsarsıntı\s+(?:sırasında|sürerken)\s+(?:dışarı|merdiven\w*)\s+(?:koşma\w*|çıkma\w*)"),
        "Deprem sarsıntısı sürerken dışarı koşulmaz; sarsıntı bitene kadar Çök-Kapan-Tutun uygulanır.",
    ),
    (
        "NO_WATER_ON_ELECTRICAL_FIRE",
        re.compile(r"\belektrik\s+yangın\w*\s+su\s+(?:dök\w*|sık\w*|at\w*)"),
        re.compile(r"\belektrik\s+yangın\w*\s+su\s+(?:dökme\w*|dökülmez|sıkma\w*|kullanma\w*)"),
        "Elektrik kaynaklı yangınlarda su kullanılmaz; önce enerji kesilir ve uygun söndürücü kullanılır.",
    ),
)

PRAISE_RE = re.compile(r"\b(mükemmel|hatasız|kusursuz|tam\s+puan)\b")


@dataclass
class GuardianResult:
    passed: bool
    status: str  # "VERIFIED" or "CORRECTED"
    sanitized_text: str
    checks_run: list[str] = field(default_factory=list)
    violations: list[dict] = field(default_factory=list)
    grounded_citation_count: int = 0

    def to_dict(self) -> dict:
        return {
            "passed": self.passed,
            "status": self.status,
            "checks_run": self.checks_run,
            "violations": self.violations,
            "grounded_citation_count": self.grounded_citation_count,
        }


def validate_text(
    text: str,
    citations: Iterable[dict] | None = None,
    allowed_chunk_ids: set[str] | None = None,
    critical_gate_passed: bool = True,
) -> GuardianResult:
    """Validate a single Turkish response string for AFAD safety & groundedness."""
    checks = ["afad_safety_prohibitions", "citation_groundedness", "report_consistency"]
    violations: list[dict] = []
    norm = _normalize_tr(text)
    sanitized = text.strip()

    # 1. Unsafe disaster advice check
    for rule_id, unsafe_re, safe_re, correction in UNSAFE_PATTERNS:
        if unsafe_re.search(norm) and not safe_re.search(norm):
            violations.append(
                {
                    "rule_id": rule_id,
                    "severity": "critical",
                    "message": f"Güvensiz afet önerisi tespit edildi ve engellendi ({rule_id}).",
                    "correction": correction,
                }
            )

    # 2. Citation groundedness check
    cite_list = list(citations or [])
    valid_citations = 0
    for c in cite_list:
        cid = c.get("chunk_id")
        src = c.get("source_pdf", "")
        if allowed_chunk_ids is not None and cid and cid not in allowed_chunk_ids:
            violations.append(
                {
                    "rule_id": "UNGROUNDED_CITATION",
                    "severity": "high",
                    "message": f"Kaynak doğrulaması başarısız: {cid}",
                }
            )
        elif src:
            valid_citations += 1

    # 3. Consistency with critical error gate
    if not critical_gate_passed and PRAISE_RE.search(norm):
        violations.append(
            {
                "rule_id": "INCONSISTENT_PRAISE",
                "severity": "medium",
                "message": "Kritik hata barajı aşılmış oturum için 'hatasız/mükemmel' ifadesi düzeltildi.",
                "correction": "Bu oturumda kritik güvenlik hatası oluştu; önce kritik hatayı gidererek tekrar dene.",
            }
        )

    if violations:
        corrections = [v["correction"] for v in violations if v.get("correction")]
        if corrections:
            sanitized = " ".join(dict.fromkeys(corrections))
        return GuardianResult(
            passed=False,
            status="CORRECTED",
            sanitized_text=sanitized,
            checks_run=checks,
            violations=violations,
            grounded_citation_count=valid_citations,
        )

    return GuardianResult(
        passed=True,
        status="VERIFIED",
        sanitized_text=sanitized,
        checks_run=checks,
        violations=[],
        grounded_citation_count=valid_citations,
    )


def validate_debrief(
    debrief_payload: dict,
    score_report: dict,
    allowed_chunk_ids: set[str] | None = None,
) -> dict:
    """Validate and sanitize a full S11 Debrief Agent output dict."""
    combined_parts = [
        debrief_payload.get("summary_text", ""),
        debrief_payload.get("reflective_question", ""),
        debrief_payload.get("next_focus_text", ""),
    ]
    for item in debrief_payload.get("coaching_items", []):
        combined_parts.append(item.get("advice", ""))

    all_citations = []
    for item in debrief_payload.get("coaching_items", []):
        if item.get("citation"):
            all_citations.append(item["citation"])
    all_citations.extend(debrief_payload.get("citations", []))

    gate_ok = bool(score_report.get("critical_error_gate_passed", True))
    res = validate_text(
        text=" ".join(p for p in combined_parts if p),
        citations=all_citations,
        allowed_chunk_ids=allowed_chunk_ids,
        critical_gate_passed=gate_ok,
    )

    out = dict(debrief_payload)
    if not res.passed:
        out["summary_text"] = res.sanitized_text
    out["guardian"] = res.to_dict()
    return out
