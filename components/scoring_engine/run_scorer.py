"""CLI runner to score Unity telemetry JSON sessions with the DAG Scoring Engine."""

import json
import sys
from pathlib import Path

from dag_scorer import score_telemetry_session

REPO_ROOT = Path(__file__).resolve().parents[2]
RAG_CHUNKS = REPO_ROOT / "data" / "processed" / "afad_rag_chunks.jsonl"
DEFAULT_SAMPLES = [
    REPO_ROOT / "data" / "samples" / "earthquake_session_sample.json",
    REPO_ROOT / "data" / "samples" / "fire_session_sample.json",
]


def main() -> None:
    paths = [Path(arg) for arg in sys.argv[1:]] if len(sys.argv) > 1 else DEFAULT_SAMPLES
    reports = []
    for p in paths:
        session = json.loads(p.read_text(encoding="utf-8"))
        reports.append(score_telemetry_session(session, rag_chunks_path=RAG_CHUNKS))
    print(json.dumps(reports, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
