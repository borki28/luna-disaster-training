"""Checks for the Turkish letter repair in the AFAD PDF ingestion."""

import json
from pathlib import Path

from data.scripts.ingest_pdfs_to_chunks import LEGACY_MARKERS, _normalize_legacy_turkish

CHUNKS_PATH = Path(__file__).resolve().parents[1] / "data" / "processed" / "afad_rag_chunks.jsonl"


def test_legacy_font_letters_are_repaired():
    assert _normalize_legacy_turkish("ﬁekil 1. Ola¤and›ﬂ› durumlar") == "Şekil 1. Olağandışı durumlar"
    assert _normalize_legacy_turkish("OLA⁄ANDIﬁI") == "OLAĞANDIŞI"


def test_stored_chunks_have_no_legacy_letters():
    for line in CHUNKS_PATH.read_text(encoding="utf-8").splitlines():
        chunk = json.loads(line)
        assert not LEGACY_MARKERS & set(chunk["text"] + chunk["section"]), chunk["chunk_id"]
