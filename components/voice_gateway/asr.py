"""Turkish ASR normalization, FLEURS-TR evaluation metrics, and pluggable ASR backend."""

from __future__ import annotations

import csv
import re
from pathlib import Path
from typing import Optional

REPO_ROOT = Path(__file__).resolve().parents[2]
FLEURS_SAMPLE_CSV = REPO_ROOT / "data" / "samples" / "fleurs_tr_sample.csv"

PUNCT_RE = re.compile(r"[^\w\sçğıöşüâîû]", re.UNICODE)
SPACE_RE = re.compile(r"\s+")


def normalize_turkish_speech(text: str) -> str:
    """Case-fold Turkish text accurately (preserving İ->i and I->ı) and strip punctuation."""
    lowered = text.replace("İ", "i").replace("I", "ı").lower()
    cleaned = PUNCT_RE.sub(" ", lowered)
    return SPACE_RE.sub(" ", cleaned).strip()


def _levenshtein(seq_a: list[str], seq_b: list[str]) -> int:
    n, m = len(seq_a), len(seq_b)
    if n == 0:
        return m
    if m == 0:
        return n
    prev = list(range(m + 1))
    for i in range(1, n + 1):
        curr = [i] + [0] * m
        a_i = seq_a[i - 1]
        for j in range(1, m + 1):
            cost = 0 if a_i == seq_b[j - 1] else 1
            curr[j] = min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost)
        prev = curr
    return prev[m]


def compute_wer(reference: str, hypothesis: str) -> float:
    ref_words = normalize_turkish_speech(reference).split()
    hyp_words = normalize_turkish_speech(hypothesis).split()
    if not ref_words:
        return 0.0 if not hyp_words else 1.0
    return round(_levenshtein(ref_words, hyp_words) / len(ref_words), 4)


def compute_cer(reference: str, hypothesis: str) -> float:
    ref_chars = list(normalize_turkish_speech(reference))
    hyp_chars = list(normalize_turkish_speech(hypothesis))
    if not ref_chars:
        return 0.0 if not hyp_chars else 1.0
    return round(_levenshtein(ref_chars, hyp_chars) / len(ref_chars), 4)


def load_fleurs_tr_summary(csv_path: Path = FLEURS_SAMPLE_CSV) -> dict:
    """Return metadata from the bundled FLEURS Turkish speech sample dataset."""
    if not csv_path.exists():
        return {"available": False, "utterances": 0, "total_duration_sec": 0.0}

    count = 0
    total_dur = 0.0
    with csv_path.open("r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            count += 1
            try:
                total_dur += float(row.get("duration_sec", 0.0))
            except ValueError:
                pass
    return {
        "available": True,
        "dataset": "google/fleurs (tr_tr)",
        "utterances": count,
        "total_duration_sec": round(total_dur, 1),
    }


def detect_asr_backends() -> dict:
    """Report which local & browser ASR/TTS backends are available."""
    has_faster_whisper = False
    has_torch = False
    try:
        import faster_whisper  # noqa: F401
        has_faster_whisper = True
    except ImportError:
        pass
    try:
        import torch  # noqa: F401
        has_torch = True
    except ImportError:
        pass

    return {
        "browser_web_speech_asr": True,
        "browser_web_speech_tts": True,
        "local_whisper_available": has_faster_whisper,
        "silero_vad_torch_available": has_torch,
        "active_vad_engine": "silero_vad" if has_torch else "energy_zcr_vad",
        "active_asr_engine": "faster_whisper" if has_faster_whisper else "web_speech_tr_tr",
    }
