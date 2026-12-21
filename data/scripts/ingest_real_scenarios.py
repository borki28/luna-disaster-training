"""Ingest real-life survivor scenarios and disaster situations into RAG indexes.

Reads `data/scenarios/real_life_scenarios.json` and
`data/scenarios/disaster_situations.json`, validates linked telemetry sessions
against `data/schemas/telemetry_session.schema.json`, writes semantic JSONL
chunks, and builds FAISS + ChromaDB vector indexes using
`Xenova/multilingual-e5-small`.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import List, Tuple

import jsonschema

try:
    from data.scripts.ingest_pdfs_to_chunks import build_vector_indexes
except ImportError:
    from ingest_pdfs_to_chunks import build_vector_indexes

ROOT = Path(__file__).resolve().parents[1]
SCENARIOS_JSON = ROOT / "scenarios" / "real_life_scenarios.json"
SITUATIONS_JSON = ROOT / "scenarios" / "disaster_situations.json"
TELEMETRY_DIR = ROOT / "scenarios" / "telemetry_sessions"
SCHEMA_PATH = ROOT / "schemas" / "telemetry_session.schema.json"

PROCESSED_DIR = ROOT / "processed"
OUT_CHUNKS_PATH = PROCESSED_DIR / "real_scenarios_rag_chunks.jsonl"
SCENARIO_FAISS_PATH = PROCESSED_DIR / "real_scenarios_faiss.index"
SCENARIO_CHROMA_DIR = PROCESSED_DIR / "real_scenarios_chroma"
SCENARIO_CHROMA_COLLECTION = "real_disaster_scenarios"

SITUATIONS_CHUNKS_PATH = PROCESSED_DIR / "disaster_situations_rag_chunks.jsonl"
SITUATIONS_FAISS_PATH = PROCESSED_DIR / "disaster_situations_faiss.index"
SITUATIONS_CHROMA_DIR = PROCESSED_DIR / "disaster_situations_chroma"
SITUATIONS_CHROMA_COLLECTION = "disaster_situations"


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


def build_situation_chunks(situations_path: Path = SITUATIONS_JSON) -> List[dict]:
    """Convert realistic situational disaster contexts into semantic RAG chunks."""
    dataset = json.loads(situations_path.read_text(encoding="utf-8"))
    chunks: List[dict] = []

    for idx, item in enumerate(dataset.get("situations", []), start=1):
        sit_id = str(item["situation_id"])
        scenario = str(item["scenario"])
        topic = str(item.get("topic") or scenario)
        title = str(item["title"])
        category = str(item["situation_category"])
        env = item.get("environment", {})
        refs = item.get("official_references", [])
        primary_url = str(refs[0].get("url", "")) if refs else ""
        primary_org = str(refs[0].get("organization", "")) if refs else ""

        hazards = " ".join(item.get("key_physical_hazards", []))
        mistakes = " ".join(item.get("critical_mistakes_to_avoid", []))
        steps = " ".join(item.get("correct_actions_step_by_step", []))
        dag_actions = ", ".join(item.get("luna_dag_relevance", {}).get("mapped_actions", []))
        related_cases = ", ".join(item.get("related_real_cases", [])) or "Genel resmi vaka/rehber"

        hazards_text = (
            f"Durum: {title} (Ortam: {env.get('setting', '')}, Kişi Durumu: {env.get('occupant_state', '')}, "
            f"Görüş: {env.get('visibility', '')}). "
            f"İlk Belirtiler ve Algı: {item['initial_cues_and_perception']} "
            f"Fiziksel Riskler: {hazards} "
            f"Kaçınılması Gereken Kritik Hatalar: {mistakes}"
        ).strip()

        protocol_text = (
            f"Durum: {title}. "
            f"Doğru Davranış Adımları: {steps} "
            f"LUNA DAG Eşlemesi: {dag_actions}. "
            f"İlgili Gerçek Tanıklıklar: {related_cases}. "
            f"Not: {item.get('luna_dag_relevance', {}).get('vr_extension_note', '')}"
        ).strip()

        base_meta = {
            "doc_id": sit_id,
            "situation_id": sit_id,
            "situation_category": category,
            "source_pdf": "disaster_situations.json",
            "source_url": primary_url,
            "source_publisher": primary_org,
            "scenario": scenario,
            "topic": topic,
            "page_start": idx,
            "page_end": idx,
            "is_official_afad": False,
            "is_situational_context": True,
        }

        chunks.append(
            {
                **base_meta,
                "chunk_id": f"{sit_id}_hazards_c001",
                "chunk_role": "situation_hazards",
                "section": f"{title} — Ortam Riskleri & Hatalar",
                "text": hazards_text,
            }
        )
        chunks.append(
            {
                **base_meta,
                "chunk_id": f"{sit_id}_protocol_c002",
                "chunk_role": "situation_protocol",
                "section": f"{title} — Doğru Davranış Protokolü",
                "text": protocol_text,
            }
        )

    return chunks


def _persist_corpus(
    chunks: List[dict],
    chunks_path: Path,
    faiss_path: Path,
    chroma_dir: Path,
    collection_name: str,
    extra_metadata_keys: Tuple[str, ...],
    build_vectors: bool,
) -> Path:
    chunks_path.parent.mkdir(parents=True, exist_ok=True)
    with chunks_path.open("w", encoding="utf-8") as f:
        for ch in chunks:
            f.write(json.dumps(ch, ensure_ascii=False) + "\n")
    print(f"Wrote {len(chunks)} chunks to {chunks_path}")

    if build_vectors and chunks:
        build_vector_indexes(
            chunks,
            faiss_path=faiss_path,
            chroma_dir=chroma_dir,
            collection_name=collection_name,
            extra_metadata_keys=extra_metadata_keys,
        )
        print(f"Wrote FAISS index: {faiss_path}")
        print(f"Wrote ChromaDB store: {chroma_dir}")
    return chunks_path


def ingest_real_scenarios(build_vectors: bool = True) -> Tuple[Path, Path]:
    validated_sessions = validate_telemetry_sessions()
    print(f"Validated {len(validated_sessions)} reconstructed telemetry sessions against schema.")

    scenario_chunks = build_scenario_chunks()
    scenarios_out = _persist_corpus(
        chunks=scenario_chunks,
        chunks_path=OUT_CHUNKS_PATH,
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
        build_vectors=build_vectors,
    )

    situation_chunks = build_situation_chunks()
    situations_out = _persist_corpus(
        chunks=situation_chunks,
        chunks_path=SITUATIONS_CHUNKS_PATH,
        faiss_path=SITUATIONS_FAISS_PATH,
        chroma_dir=SITUATIONS_CHROMA_DIR,
        collection_name=SITUATIONS_CHROMA_COLLECTION,
        extra_metadata_keys=(
            "situation_id",
            "situation_category",
            "source_url",
            "source_publisher",
            "chunk_role",
            "is_situational_context",
        ),
        build_vectors=build_vectors,
    )
    return scenarios_out, situations_out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Ingest real-life disaster scenarios & situations into RAG chunks & vector stores."
    )
    parser.add_argument("--chunks-only", action="store_true", help="Skip building FAISS/Chroma vector indexes.")
    args = parser.parse_args()
    ingest_real_scenarios(build_vectors=not args.chunks_only)
