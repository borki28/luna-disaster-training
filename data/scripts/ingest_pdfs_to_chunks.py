"""Ingest AFAD PDF documents into clean JSONL chunks and vector indexes (FAISS + ChromaDB).

Reads all PDFs in data/afad-pdfs/ with pypdf, cleans PDF layout/legacy-encoding
artifacts, extracts section-aware chunks with page provenance, and indexes them
into both FAISS (afad_faiss.index) and ChromaDB (afad_chroma/).
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
from collections.abc import Iterable
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
PDF_DIR = ROOT / "afad-pdfs"
SOURCES_JSON = PDF_DIR / "sources.json"
PROCESSED_DIR = ROOT / "processed"
OUT_PATH = PROCESSED_DIR / "afad_rag_chunks.jsonl"
FAISS_PATH = PROCESSED_DIR / "afad_faiss.index"
CHROMA_DIR = PROCESSED_DIR / "afad_chroma"
CHROMA_COLLECTION = "afad_rules"

LEGACY_TR_MAP = str.maketrans(
    {
        "È": "ı",
        "è": "ğ",
        "é": "İ",
        "ê": "Ş",
        "ë": "ş",
        "×": "ı",
        "ù": "ğ",
        "ú": "İ",
        "û": "Ş",
        "À": "fi",
        "‹": "İ",
        "›": "ı",
        "¤": "ğ",
        "⁄": "Ğ",
        "ﬂ": "ş",
        "ﬁ": "Ş",
        "Ġ": "İ",
    }
)
LEGACY_MARKERS = set("Èèë×ùúûÀ‹›¤⁄ﬂﬁĠ")

BOILERPLATE_PATTERNS = (
    re.compile(r"\.fh\d+\b", re.I),
    re.compile(r"\.indd\b", re.I),
    re.compile(r"\bC\s*M\s*Y\s+CM\s+MY\s+CY\s+CMY\s+K\b", re.I),
    re.compile(r"(?:AFETLERE MÜDAHALE GENEL MÜDÜRLÜĞÜ|HİZMETE ÖZEL)", re.I),
    re.compile(r"^\s*ANKARA\s*20\d{2}\s*$", re.I),
    re.compile(r"^\s*(?:T\.C\.\s*İÇİŞLERİ BAKANLIĞI|AFET VE ACİL DURUM YÖNETİMİ BAŞKANLIĞI)\s*$", re.I),
    re.compile(
        r"^\s*(?:YANGIN TEMEL EĞİTİMİ|ENKAZDA ARAMA VE KURTARMA TEMEL EĞİTİMİ|OLAY YERİ YÖNETİMİ TEMEL EĞİTİMİ)\s*$",
        re.I,
    ),
    re.compile(r"^\s*(?:YORA\s+(?:KAPAK|GİRİŞ|GIRIS)|ILK\s*72\s*SAAT\s*KAPAK|ODD\s*KAPAK|ÖN\s+ARKA)\b", re.I),
    re.compile(r"^\s*[IVXLCDM]{1,6}\s*$"),
    re.compile(r"^\s*\d{1,3}\s*$"),
)

SECTION_RE = re.compile(
    r"^(?:##\s+.+|(?:\d+(?:\.\d+){0,2}\.\s+[A-ZÇĞİÖŞÜ].+)|(?:BÖLÜM\s+\d+.*)|(?:[A-ZÇĞİÖŞÜ][A-ZÇĞİÖŞÜ0-9\s\-–:/()]{6,75}))$"
)
TOC_DOT_RE = re.compile(r"\.{5,}")


def _load_sources_meta() -> dict[str, dict]:
    if not SOURCES_JSON.exists():
        return {}
    entries = json.loads(SOURCES_JSON.read_text(encoding="utf-8"))
    return {Path(str(e["filename"])).stem: e for e in entries}


def _normalize_legacy_turkish(text: str) -> str:
    if any(ch in LEGACY_MARKERS for ch in text):
        text = text.translate(LEGACY_TR_MAP)
        # Collapse Quark/FreeHand duplicated uppercase headings like GİRİŞGİRİŞ
        text = re.sub(r"\b([A-ZÇĞİÖŞÜ]{4,})\1+\b", r"\1", text)
    return text


def _clean_page_text(raw_text: str) -> str:
    text = _normalize_legacy_turkish(raw_text)
    text = text.replace("\u00ad", "")
    # Join hyphenated line breaks inside Turkish words
    text = re.sub(r"([A-Za-zÇĞİÖŞÜçğıöşü])-\s*\n\s*([a-zçğıöşü])", r"\1\2", text)

    cleaned_lines: list[str] = []
    for raw_line in text.splitlines():
        line = re.sub(r"birey\s+aile\.indd\s+[\d.\s:]+", " ", raw_line, flags=re.I)
        line = re.sub(r"\s+", " ", line).strip()
        if not line:
            continue
        if len(line) <= 95 and any(pat.search(line) for pat in BOILERPLATE_PATTERNS):
            continue
        cleaned_lines.append(line)
    return "\n".join(cleaned_lines)


def _is_noise_page(cleaned_text: str) -> bool:
    if len(cleaned_text) < 80:
        return True
    lines = cleaned_text.splitlines()
    dot_lines = sum(1 for ln in lines if TOC_DOT_RE.search(ln))
    if dot_lines >= 3:
        return True
    lower = cleaned_text.lower()
    if "içindekiler" in lower and dot_lines >= 1:
        return True
    if "isbn" in lower and "yayına hazırlayan" in lower:
        return True
    if lines and lines[0].strip().lower() in ("hazırlayanlar", "katkıda bulunanlar", "komisyon", "içindekiler"):
        return True
    if lower.startswith("hazırlayanlar\n") or "hazırlayanlar" in lower[:60]:
        return True
    if lower.startswith("kaynakça") or lower.startswith("kaynaklar"):
        return True
    citation_lines = sum(
        1
        for ln in lines
        if re.match(r"^\d{1,3}\.\s+(?:\([^)]+\)|[A-ZÇĞİÖŞÜ])", ln) and re.search(r"\b(?:19|20)\d{2}\b", ln)
    )
    return citation_lines >= 4


def extract_pdf_pages(pdf_path: Path) -> list[tuple[int, str]]:
    """Extract cleaned (1-based page_num, text) pairs from a PDF using pypdf."""
    try:
        reader = PdfReader(str(pdf_path))
        pages: list[tuple[int, str]] = []
        in_bibliography = False
        for idx, page in enumerate(reader.pages, start=1):
            cleaned = _clean_page_text(page.extract_text() or "")
            lower = cleaned.lower()
            first_line = cleaned.splitlines()[0].strip().lower() if cleaned.splitlines() else ""
            if idx >= len(reader.pages) * 0.5 and (lower.startswith("kaynakça") or first_line == "kaynaklar"):
                in_bibliography = True
                continue
            if in_bibliography:
                # Stop skipping if a non-citation appendix section clearly starts
                if re.search(r"\b(?:ek-\d+|ek\s+\d+)\b", lower[:60]):
                    in_bibliography = False
                else:
                    continue
            if not _is_noise_page(cleaned):
                pages.append((idx, cleaned))
        if pages:
            return pages
    except Exception:
        txt_mirror = pdf_path.with_suffix(".txt")
        if txt_mirror.exists():
            return [(1, txt_mirror.read_text(encoding="utf-8"))]
        raise

    txt_mirror = pdf_path.with_suffix(".txt")
    if txt_mirror.exists():
        return [(1, txt_mirror.read_text(encoding="utf-8"))]
    return []


def _classify_scenario_and_topic(text: str, doc_id: str, doc_meta: dict) -> tuple[str, str]:
    lower = text.lower()
    doc_lower = doc_id.lower()
    default_scenario = str(doc_meta.get("primary_scenario") or ("fire" if "yangin" in doc_lower else "earthquake"))

    fire_hits = sum(
        lower.count(k) for k in ("yangın", "yangin", "alev", "söndür", "sondur", "duman", "itfaiye", "yanıcı")
    )
    eq_hits = sum(lower.count(k) for k in ("deprem", "sarsıntı", "sarsinti", "enkaz", "fay", "çök-kapan", "cok-kapan"))

    if default_scenario == "fire":
        scenario = "earthquake" if eq_hits >= 3 and fire_hits == 0 else "fire"
    else:
        scenario = "fire" if fire_hits >= 3 and fire_hits > eq_hits * 2 else "earthquake"

    first_aid_hits = sum(
        lower.count(k)
        for k in ("ilk yardım", "ilkyardım", "kanama", "kırık", "yanık", "solunum", "triyaj", "kalp masaj")
    )
    evac_hits = sum(
        lower.count(k)
        for k in ("tahliye", "toplanma alan", "asansör", "asansor", "çıkış kapı", "cikis kapi", "merdiven")
    )
    prep_hits = sum(
        lower.count(k)
        for k in ("afet çanta", "acil durum çanta", "sabitle", "l profil", "ilk 72 saat", "aile afet plan")
    )

    scores = {
        "first_aid": first_aid_hits,
        "evacuation": evac_hits,
        "preparedness": prep_hits,
        "fire": fire_hits,
        "earthquake": eq_hits,
    }
    topic = max(scores, key=lambda k: scores[k])
    if scores[topic] == 0:
        topic = scenario
    return scenario, topic


def _split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return [p.strip() for p in parts if p.strip()]


def chunk_document(
    doc_id: str,
    pages: Iterable[tuple[int, str]],
    source_pdf: str,
    doc_meta: dict | None = None,
    target_chars: int = 650,
    max_chars: int = 900,
    overlap_chars: int = 120,
) -> list[dict]:
    """Chunk cleaned PDF pages into overlapping semantic units with metadata."""
    meta = doc_meta or {}
    is_official = bool(meta) or ("sample" not in doc_id.lower())
    chunks: list[dict] = []
    current_section = str(meta.get("title") or "Genel")
    buf_sentences: list[str] = []
    buf_pages: list[int] = []

    def flush(keep_overlap: bool = True) -> None:
        nonlocal buf_sentences, buf_pages
        if not buf_sentences:
            return
        body = re.sub(r"\s+", " ", " ".join(buf_sentences)).strip()
        if len(body) >= 90 or (len(body) >= 35 and not is_official):
            scenario, topic = _classify_scenario_and_topic(f"{current_section} {body}", doc_id, meta)
            chunks.append(
                {
                    "chunk_id": f"{doc_id}_c{len(chunks) + 1:03d}",
                    "doc_id": doc_id,
                    "source_pdf": source_pdf,
                    "scenario": scenario,
                    "topic": topic,
                    "section": current_section[:140],
                    "page_start": min(buf_pages) if buf_pages else 1,
                    "page_end": max(buf_pages) if buf_pages else 1,
                    "is_official_afad": is_official,
                    "text": body,
                }
            )
        if keep_overlap and overlap_chars > 0:
            tail: list[str] = []
            tail_len = 0
            for sent in reversed(buf_sentences):
                if tail_len + len(sent) > overlap_chars and tail:
                    break
                tail.insert(0, sent)
                tail_len += len(sent) + 1
            buf_sentences = tail
            buf_pages = [buf_pages[-1]] if buf_pages and tail else []
        else:
            buf_sentences = []
            buf_pages = []

    for page_num, page_text in pages:
        for raw_line in page_text.splitlines():
            line = raw_line.strip()
            if not line:
                continue
            if line.startswith("## "):
                flush(keep_overlap=False)
                current_section = line[3:].strip()
                continue
            if line.startswith("# "):
                continue
            if SECTION_RE.match(line) and len(line) <= 100 and not line.endswith("."):
                flush(keep_overlap=False)
                current_section = line
                continue

            line_clean = line.lstrip("- ").strip()
            for sent in _split_sentences(line_clean):
                cur_len = sum(len(s) + 1 for s in buf_sentences)
                if buf_sentences and (cur_len + len(sent) > max_chars or (cur_len >= target_chars and len(sent) > 60)):
                    flush(keep_overlap=True)
                buf_sentences.append(sent)
                buf_pages.append(page_num)

    flush(keep_overlap=False)
    return chunks


def build_vector_indexes(
    chunks: list[dict],
    faiss_path: Path = FAISS_PATH,
    chroma_dir: Path = CHROMA_DIR,
    collection_name: str = CHROMA_COLLECTION,
    extra_metadata_keys: tuple[str, ...] = (),
) -> None:
    """Embed all chunks and persist both FAISS and ChromaDB vector indexes."""
    import chromadb
    import faiss

    try:
        from data.scripts.rag_embeddings import embed_passages
    except ImportError:
        from rag_embeddings import embed_passages

    passages = [f"{c['section']}. {c['text']}" for c in chunks]
    embeddings = embed_passages(passages, batch_size=32)

    # 1. Persist FAISS IndexFlatIP (cosine similarity via L2-normalized vectors)
    faiss_path.parent.mkdir(parents=True, exist_ok=True)
    index = faiss.IndexFlatIP(embeddings.shape[1])
    index.add(embeddings)
    faiss.write_index(index, str(faiss_path))

    # 2. Persist ChromaDB collection
    if chroma_dir.exists():
        shutil.rmtree(chroma_dir)
    chroma_dir.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(chroma_dir))
    collection = client.get_or_create_collection(
        name=collection_name,
        metadata={"hnsw:space": "cosine"},
    )

    def _chunk_meta(c: dict) -> dict:
        meta = {
            "doc_id": str(c["doc_id"]),
            "source_pdf": str(c.get("source_pdf", "")),
            "scenario": str(c["scenario"]),
            "topic": str(c["topic"]),
            "section": str(c["section"]),
            "page_start": int(c.get("page_start", 1)),
            "page_end": int(c.get("page_end", 1)),
            "is_official_afad": bool(c.get("is_official_afad", False)),
        }
        for key in extra_metadata_keys:
            val = c.get(key)
            if isinstance(val, (str, int, float, bool)):
                meta[key] = val
        return meta

    batch_size = 200
    for start in range(0, len(chunks), batch_size):
        batch = chunks[start : start + batch_size]
        emb_batch = embeddings[start : start + batch_size].tolist()
        collection.add(
            ids=[c["chunk_id"] for c in batch],
            embeddings=emb_batch,
            documents=[c["text"] for c in batch],
            metadatas=[_chunk_meta(c) for c in batch],
        )


def build_rag_corpus(build_vectors: bool = True) -> Path:
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    sources_meta = _load_sources_meta()
    all_chunks: list[dict] = []

    for pdf_path in sorted(PDF_DIR.glob("*.pdf")):
        pages = extract_pdf_pages(pdf_path)
        meta = sources_meta.get(pdf_path.stem, {})
        doc_chunks = chunk_document(
            doc_id=pdf_path.stem,
            pages=pages,
            source_pdf=pdf_path.name,
            doc_meta=meta,
        )
        all_chunks.extend(doc_chunks)
        print(f"Chunked {pdf_path.name}: {len(pages)} pages -> {len(doc_chunks)} chunks")

    with OUT_PATH.open("w", encoding="utf-8") as f:
        for ch in all_chunks:
            f.write(json.dumps(ch, ensure_ascii=False) + "\n")
    print(f"Wrote {len(all_chunks)} chunks to {OUT_PATH}")

    if build_vectors and all_chunks:
        build_vector_indexes(all_chunks)
        print(f"Wrote FAISS index: {FAISS_PATH}")
        print(f"Wrote ChromaDB store: {CHROMA_DIR}")

    return OUT_PATH


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ingest AFAD PDFs into RAG chunks & vector stores.")
    parser.add_argument("--chunks-only", action="store_true", help="Skip building FAISS/Chroma vector indexes.")
    args = parser.parse_args()
    build_rag_corpus(build_vectors=not args.chunks_only)
