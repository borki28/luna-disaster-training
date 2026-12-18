"""Ingest AFAD PDF/text documents into JSONL chunks for Debrief Agent RAG."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PDF_DIR = ROOT / "afad-pdfs"
OUT_PATH = ROOT / "processed" / "afad_rag_chunks.jsonl"


def extract_text_from_pdf(pdf_path: Path) -> str:
    try:
        from pypdf import PdfReader  # type: ignore

        reader = PdfReader(str(pdf_path))
        return "\n".join((page.extract_text() or "") for page in reader.pages)
    except Exception:
        txt_mirror = pdf_path.with_suffix(".txt")
        if txt_mirror.exists():
            return txt_mirror.read_text(encoding="utf-8")
        raise


def chunk_document(doc_id: str, text: str, max_chars: int = 450) -> list[dict]:
    scenario = "earthquake" if "deprem" in doc_id.lower() else "fire"
    chunks: list[dict] = []
    current_section = "Genel"
    buffer: list[str] = []

    def flush() -> None:
        if not buffer:
            return
        body = " ".join(buffer).strip()
        if body:
            chunks.append(
                {
                    "chunk_id": f"{doc_id}_c{len(chunks) + 1:02d}",
                    "doc_id": doc_id,
                    "scenario": scenario,
                    "section": current_section,
                    "text": body,
                }
            )
        buffer.clear()

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("## "):
            flush()
            current_section = line[3:].strip()
            continue
        if line.startswith("# "):
            continue
        if sum(len(x) for x in buffer) + len(line) > max_chars:
            flush()
        buffer.append(line.lstrip("- ").strip())

    flush()
    return chunks


def build_rag_corpus() -> Path:
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    all_chunks: list[dict] = []
    for pdf_path in sorted(PDF_DIR.glob("*.pdf")):
        text = extract_text_from_pdf(pdf_path)
        all_chunks.extend(chunk_document(pdf_path.stem, text))

    with OUT_PATH.open("w", encoding="utf-8") as f:
        for ch in all_chunks:
            f.write(json.dumps(ch, ensure_ascii=False) + "\n")
    return OUT_PATH


if __name__ == "__main__":
    out = build_rag_corpus()
    print(f"Wrote RAG corpus: {out}")
