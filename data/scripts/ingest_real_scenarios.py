"""Ingest curated real-life earthquake & fire survivor scenarios into RAG indexes.

Reads `data/scenarios/real_life_scenarios.json`, validates linked telemetry
sessions against `data/schemas/telemetry_session.schema.json`, writes semantic
chunks to `data/processed/real_scenarios_rag_chunks.jsonl`, and builds FAISS +
ChromaDB vector indexes using `Xenova/multilingual-e5-small`.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import List

import jsonschema

try:
    from data.scripts.ingest_pdfs_to_chunks import build_vector_indexes
except ImportError:
    from ingest_pdfs_to_chunks import build_vector_indexes

ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = ROOT.parent
SCENARIOS_JSON = ROOT / "scenarios" / "real_life_scenarios.json"
TELEMETRY_DIR = ROOT / "scenarios" / "telemetry_sessions"
SCHEMA_PATH = ROOT / "schemas" / "telemetry_session.schema.json"

PROCESSED_DIR = ROOT / "processed"
OUT_CHUNKS_PATH = PROCESSED_DIR / "real_scenarios_rag_chunks.jsonl"
SCENARIO_FAISS_PATH = PROCESSED_DIR / "real_scenarios_faiss.index"
SCENARIO_CHROMA_DIR = PROCESSED_DIR / "real_scenarios_chroma"
SCENARIO_CHROMA_COLLECTION = "real_disaster_scenarios"


def validate_telemetry_sessions() -> List[Path]:
    """Validate all reconstructed telemetry JSON sessions against the schema."""
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    validated: List[Path] = []
    for path in sorted(TELEMETRY_DIR.glob("*.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        jsonschema.validate(instance=payload, schema=schema)
        validated.append(path)
    return validated


def build_scenario_chunks(scenarios_path: Path = SCENARIOS_JSON) -> List[dict]:
    """Convert real-life survivor scenario records into semantic RAG chunks."""
    dataset = json.loads(scenarios_path.read_text(encoding="utf-8"))
    chunks: List[dict] = []

    for idx, item in enumerate(dataset.get("scenarios", []), start=1):
        sid = str(item["scenario_id"])
        scenario = str(item["scenario"])
        topic = str(item.get("topic") or scenario)
        title = str(item["title"])
        narrator = str(item["narrator"])
        event_name = str(item["event_name"])
        event_date = str(item["event_date"])
        location = str(item["location"])
        source = item.get("source", {})
        source_url = str(source.get("url", ""))
        source_pub = str(source.get("publisher", ""))

        quotes_text = " ".join(f'"{q}"' for q in item.get("verified_quotes", []))
        story_text = (
            f"{event_name} ({event_date}, {location}) — Anlatan: {narrator}. "
            f"{item['survivor_testimony_summary']} "
            f"Doğrulanmış tanıklık ifadeleri: {quotes_text}"
        ).strip()

        timeline_parts = [
            f"[{step.get('phase', 'step')}] {step['action']} ({step.get('outcome_effect', '')})"
            for step in item.get("human_behavior_timeline", [])
        ]
        hazards_text = " ".join(item.get("critical_errors_or_hazards", []))
        afad_text = " ".join(item.get("afad_rules_alignment", []))
        lessons_text = " ".join(item.get("training_lessons_tr", []))
        dag_actions = ", ".join(item.get("dag_actions_observed", [])) or "Yok (enkaz/mahsur kalma)"

        analysis_text = (
            f"Olay: {event_name} | Anlatan: {narrator}. "
            f"Davranış Zaman Çizelgesi: {' -> '.join(timeline_parts)}. "
            f"Gözlemlenen LUNA DAG Aksiyonları: {dag_actions}. "
            f"Kritik Hatalar ve Riskler: {hazards_text} "
            f"AFAD Kuralları ile Uyum: {afad_text} "
            f"Eğitim Çıkarımları: {lessons_text}"
        ).strip()

        base_meta = {
            "doc_id": sid,
            "scenario_id": sid,
            "source_pdf": "real_life_scenarios.json",
            "source_url": source_url,
            "source_publisher": source_pub,
            "narrator": narrator,
            "event_name": event_name,
            "event_date": event_date,
            "location": location,
            "scenario": scenario,
            "topic": topic,
            "page_start": idx,
            "page_end": idx,
            "is_official_afad": False,
            "is_real_survivor_account": True,
        }

        chunks.append(
            {
                **base_meta,
                "chunk_id": f"{sid}_story_c001",
                "chunk_role": "survivor_testimony",
                "section": f"{title} — Gerçek Tanıklık",
                "text": story_text,
            }
        )
        chunks.append(
            {
                **base_meta,
                "chunk_id": f"{sid}_analysis_c002",
                "chunk_role": "behavioral_analysis",
                "section": f"{title} — Davranış Analizi & AFAD Dersleri",
                "text": analysis_text,
            }
        )

    return chunks


def ingest_real_scenarios(build_vectors: bool = True) -> Path:
    validated_sessions = validate_telemetry_sessions()
    print(f"Validated {len(validated_sessions)} reconstructed telemetry sessions against schema.")

    chunks = build_scenario_chunks()
    OUT_CHUNKS_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_CHUNKS_PATH.open("w", encoding="utf-8") as f:
        for ch in chunks:
            f.write(json.dumps(ch, ensure_ascii=False) + "\n")
    print(f"Wrote {len(chunks)} real-life scenario chunks to {OUT_CHUNKS_PATH}")

    if build_vectors and chunks:
        build_vector_indexes(
            chunks,
            faiss_path=SCENARIO_FAISS_PATH,
            chroma_dir=SCENARIO_CHROMA_DIR,
            collection_name=SCENARIO_CHROMA_COLLECTION,
            extra_metadata_keys=(
                "scenario_id",
                "source_url",
                "source_publisher",
                "narrator",
                "event_name",
                "event_date",
                "location",
                "chunk_role",
                "is_real_survivor_account",
            ),
        )
        print(f"Wrote FAISS index: {SCENARIO_FAISS_PATH}")
        print(f"Wrote ChromaDB store: {SCENARIO_CHROMA_DIR}")

    return OUT_CHUNKS_PATH


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ingest real-life disaster scenarios into RAG chunks & vector stores.")
    parser.add_argument("--chunks-only", action="store_true", help="Skip building FAISS/Chroma vector indexes.")
    args = parser.parse_args()
    ingest_real_scenarios(build_vectors=not args.chunks_only)
