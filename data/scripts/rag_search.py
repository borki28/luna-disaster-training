"""RAG retrieval API & CLI over AFAD PDF chunks (FAISS + ChromaDB + Turkish BM25 hybrid).

Primary interface for Component 10 (Debrief Agent) and Component 12 (Agentic AI):
    from data.scripts.rag_search import search_afad_rules
    rules = search_afad_rules("Deprem anında pencere kenarında ne yapmalıyım?", top_k=3)
"""

from __future__ import annotations

import argparse
import json
import math
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional, Sequence

import numpy as np

try:
    from data.scripts.rag_embeddings import EmbeddingModelUnavailableError, embed_queries
except ImportError:
    from rag_embeddings import EmbeddingModelUnavailableError, embed_queries

ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = ROOT / "processed"
CHUNKS_PATH = PROCESSED_DIR / "afad_rag_chunks.jsonl"
FAISS_PATH = PROCESSED_DIR / "afad_faiss.index"
CHROMA_DIR = PROCESSED_DIR / "afad_chroma"
CHROMA_COLLECTION = "afad_rules"

SCENARIO_CHUNKS_PATH = PROCESSED_DIR / "real_scenarios_rag_chunks.jsonl"
SCENARIO_FAISS_PATH = PROCESSED_DIR / "real_scenarios_faiss.index"
SCENARIO_CHROMA_DIR = PROCESSED_DIR / "real_scenarios_chroma"
SCENARIO_CHROMA_COLLECTION = "real_disaster_scenarios"

SITUATIONS_CHUNKS_PATH = PROCESSED_DIR / "disaster_situations_rag_chunks.jsonl"
SITUATIONS_FAISS_PATH = PROCESSED_DIR / "disaster_situations_faiss.index"
SITUATIONS_CHROMA_DIR = PROCESSED_DIR / "disaster_situations_chroma"
SITUATIONS_CHROMA_COLLECTION = "disaster_situations"

TR_ASCII_FOLD = str.maketrans("çğıöşüâîû", "cgiosuaiu")
TOKEN_RE = re.compile(r"[a-z0-9çğıöşüâîû]+")


def _normalize_tr(text: str) -> str:
    lowered = text.replace("İ", "i").replace("I", "ı").lower()
    return lowered.translate(TR_ASCII_FOLD)


def _tokenize_tr(text: str) -> List[str]:
    norm = _normalize_tr(text)
    tokens = TOKEN_RE.findall(norm)
    # Include light 5-char prefix stems for Turkish agglutinative matching
    expanded: List[str] = []
    for tok in tokens:
        expanded.append(tok)
        if len(tok) >= 6:
            expanded.append(tok[:5])
    return expanded


class _AFADRagStore:
    def __init__(
        self,
        chunks_path: Path = CHUNKS_PATH,
        faiss_path: Path = FAISS_PATH,
        chroma_dir: Path = CHROMA_DIR,
        collection_name: str = CHROMA_COLLECTION,
    ) -> None:
        self.chunks_path = chunks_path
        self.faiss_path = faiss_path
        self.chroma_dir = chroma_dir
        self.collection_name = collection_name
        self.chunks: List[dict] = []
        self.chunk_by_id: Dict[str, int] = {}
        self.doc_tokens: List[Counter[str]] = []
        self.doc_lengths: List[int] = []
        self.idf: Dict[str, float] = {}
        self.avg_dl: float = 1.0
        self._faiss_index = None
        self._chroma_collection = None
        self._load_chunks()

    def _load_chunks(self) -> None:
        if not self.chunks_path.exists():
            raise FileNotFoundError(f"RAG chunks file not found: {self.chunks_path}")
        for line in self.chunks_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                idx = len(self.chunks)
                chunk = json.loads(line)
                self.chunks.append(chunk)
                self.chunk_by_id[str(chunk["chunk_id"])] = idx

        df: Counter[str] = Counter()
        for ch in self.chunks:
            toks = _tokenize_tr(f"{ch.get('section', '')} {ch.get('text', '')}")
            counts = Counter(toks)
            self.doc_tokens.append(counts)
            self.doc_lengths.append(sum(counts.values()))
            for term in counts:
                df[term] += 1

        n_docs = max(len(self.chunks), 1)
        self.avg_dl = sum(self.doc_lengths) / n_docs if self.doc_lengths else 1.0
        self.idf = {
            term: math.log((n_docs - freq + 0.5) / (freq + 0.5) + 1.0)
            for term, freq in df.items()
        }

    def _get_faiss(self):
        if self._faiss_index is None and self.faiss_path.exists():
            import faiss

            self._faiss_index = faiss.read_index(str(self.faiss_path))
        return self._faiss_index

    def _get_chroma(self):
        if self._chroma_collection is None and self.chroma_dir.exists():
            import chromadb

            client = chromadb.PersistentClient(path=str(self.chroma_dir))
            self._chroma_collection = client.get_collection(name=self.collection_name)
        return self._chroma_collection

    def bm25_scores(self, query: str, indices: Sequence[int]) -> Dict[int, float]:
        q_tokens = _tokenize_tr(query)
        if not q_tokens:
            return {i: 0.0 for i in indices}
        k1 = 1.5
        b = 0.75
        scores: Dict[int, float] = {}
        for idx in indices:
            counts = self.doc_tokens[idx]
            dl = max(self.doc_lengths[idx], 1)
            score = 0.0
            for term in q_tokens:
                tf = counts.get(term, 0)
                if tf == 0:
                    continue
                idf = self.idf.get(term, 0.0)
                denom = tf + k1 * (1.0 - b + b * dl / max(self.avg_dl, 1.0))
                score += idf * (tf * (k1 + 1.0)) / denom
            scores[idx] = score
        return scores

    def _filter_indices(self, scenario: Optional[str], topic: Optional[str]) -> List[int]:
        out: List[int] = []
        for idx, ch in enumerate(self.chunks):
            if scenario and ch.get("scenario") != scenario:
                continue
            if topic and ch.get("topic") != topic:
                continue
            out.append(idx)
        return out

    def _dense_scores_faiss(self, query_vec: np.ndarray, k: int) -> Dict[int, float]:
        index = self._get_faiss()
        if index is None or index.ntotal == 0:
            return {}
        n_search = min(k, index.ntotal)
        sims, ids = index.search(query_vec, n_search)
        return {
            int(doc_idx): float(sim)
            for doc_idx, sim in zip(ids[0], sims[0])
            if doc_idx >= 0
        }

    def _dense_scores_chroma(
        self,
        query_vec: np.ndarray,
        k: int,
        scenario: Optional[str],
        topic: Optional[str],
    ) -> Dict[int, float]:
        col = self._get_chroma()
        if col is None:
            return {}
        where_clauses = []
        if scenario:
            where_clauses.append({"scenario": scenario})
        if topic:
            where_clauses.append({"topic": topic})
        where: Optional[dict] = None
        if len(where_clauses) == 1:
            where = where_clauses[0]
        elif len(where_clauses) > 1:
            where = {"$and": where_clauses}

        res = col.query(
            query_embeddings=query_vec.tolist(),
            n_results=min(k, max(col.count(), 1)),
            where=where,
        )
        out: Dict[int, float] = {}
        for cid, dist in zip(res["ids"][0], res["distances"][0]):
            idx = self.chunk_by_id.get(str(cid))
            if idx is not None:
                out[idx] = float(1.0 - dist)
        return out

    def search(
        self,
        query: str,
        top_k: int = 3,
        scenario: Optional[str] = None,
        topic: Optional[str] = None,
        backend: str = "hybrid",
    ) -> List[dict]:
        if top_k <= 0 or not query.strip():
            return []

        eligible = self._filter_indices(scenario=scenario, topic=topic)
        if not eligible:
            return []
        eligible_set = set(eligible)

        bm25 = self.bm25_scores(query, eligible)
        dense: Dict[int, float] = {}

        if backend in ("hybrid", "faiss", "chroma"):
            try:
                q_vec = embed_queries([query])
                n_fetch = len(self.chunks) if backend == "hybrid" else max(top_k * 8, 25)
                if backend == "chroma":
                    dense = self._dense_scores_chroma(q_vec, k=n_fetch, scenario=scenario, topic=topic)
                else:
                    dense = self._dense_scores_faiss(q_vec, k=n_fetch)
                    if not dense:
                        dense = self._dense_scores_chroma(q_vec, k=n_fetch, scenario=scenario, topic=topic)
            except EmbeddingModelUnavailableError:
                dense = {}

        if backend == "lexical" or not dense:
            ranked_indices = sorted(eligible, key=lambda i: bm25.get(i, 0.0), reverse=True)[:top_k]
            final_scores = {i: round(bm25.get(i, 0.0), 4) for i in ranked_indices}
        elif backend in ("faiss", "chroma"):
            filtered_dense = {i: s for i, s in dense.items() if i in eligible_set}
            ranked_indices = sorted(filtered_dense, key=lambda i: filtered_dense[i], reverse=True)[:top_k]
            final_scores = {i: round(filtered_dense[i], 4) for i in ranked_indices}
        else:
            # Hybrid fusion: normalize dense and BM25 across eligible chunks
            filtered_dense = {i: dense.get(i, 0.0) for i in eligible}
            d_vals = list(filtered_dense.values())
            d_min, d_max = min(d_vals), max(d_vals)
            d_span = max(d_max - d_min, 1e-6)

            b_vals = [bm25.get(i, 0.0) for i in eligible]
            b_max = max(b_vals) if b_vals else 0.0
            b_span = max(b_max, 1e-6)

            combined: Dict[int, float] = {}
            for i in eligible:
                d_norm = (filtered_dense[i] - d_min) / d_span
                b_norm = bm25.get(i, 0.0) / b_span if b_max > 0 else 0.0
                combined[i] = 0.65 * d_norm + 0.35 * b_norm

            ranked_indices = sorted(eligible, key=lambda i: combined[i], reverse=True)[:top_k]
            final_scores = {i: round(combined[i], 4) for i in ranked_indices}

        results: List[dict] = []
        for rank, idx in enumerate(ranked_indices, start=1):
            ch = self.chunks[idx]
            item = {
                "rank": rank,
                "score": final_scores[idx],
                "chunk_id": ch["chunk_id"],
                "doc_id": ch["doc_id"],
                "source_pdf": ch.get("source_pdf", f"{ch['doc_id']}.pdf"),
                "scenario": ch["scenario"],
                "topic": ch.get("topic", ch["scenario"]),
                "section": ch["section"],
                "page_start": ch.get("page_start", 1),
                "page_end": ch.get("page_end", 1),
                "text": ch["text"],
            }
            for opt_key in (
                "scenario_id",
                "situation_id",
                "situation_category",
                "narrator",
                "event_name",
                "event_date",
                "location",
                "source_url",
                "source_publisher",
                "chunk_role",
                "is_real_survivor_account",
                "is_situational_context",
            ):
                if opt_key in ch:
                    item[opt_key] = ch[opt_key]
            results.append(item)
        return results


@lru_cache(maxsize=6)
def _get_store(
    chunks_path_str: str,
    faiss_path_str: str = str(FAISS_PATH.resolve()),
    chroma_dir_str: str = str(CHROMA_DIR.resolve()),
    collection_name: str = CHROMA_COLLECTION,
) -> _AFADRagStore:
    return _AFADRagStore(
        chunks_path=Path(chunks_path_str),
        faiss_path=Path(faiss_path_str),
        chroma_dir=Path(chroma_dir_str),
        collection_name=collection_name,
    )


def search_afad_rules(
    query: str,
    top_k: int = 3,
    scenario: Optional[str] = None,
    topic: Optional[str] = None,
    backend: str = "hybrid",
    chunks_path: Path = CHUNKS_PATH,
) -> List[dict]:
    """Return top-k AFAD rules matching a Turkish or English disaster query."""
    store = _get_store(
        str(chunks_path.resolve()),
        str(FAISS_PATH.resolve()),
        str(CHROMA_DIR.resolve()),
        CHROMA_COLLECTION,
    )
    return store.search(query=query, top_k=top_k, scenario=scenario, topic=topic, backend=backend)


def search_real_scenarios(
    query: str,
    top_k: int = 3,
    scenario: Optional[str] = None,
    topic: Optional[str] = None,
    backend: str = "hybrid",
    chunks_path: Path = SCENARIO_CHUNKS_PATH,
) -> List[dict]:
    """Return top-k real-life survivor earthquake/fire scenarios matching a query."""
    store = _get_store(
        str(chunks_path.resolve()),
        str(SCENARIO_FAISS_PATH.resolve()),
        str(SCENARIO_CHROMA_DIR.resolve()),
        SCENARIO_CHROMA_COLLECTION,
    )
    return store.search(query=query, top_k=top_k, scenario=scenario, topic=topic, backend=backend)


def search_disaster_situations(
    query: str,
    top_k: int = 3,
    scenario: Optional[str] = None,
    topic: Optional[str] = None,
    backend: str = "hybrid",
    chunks_path: Path = SITUATIONS_CHUNKS_PATH,
) -> List[dict]:
    """Return top-k realistic disaster situations (sleeping, home, kitchen, work, car, etc.)."""
    store = _get_store(
        str(chunks_path.resolve()),
        str(SITUATIONS_FAISS_PATH.resolve()),
        str(SITUATIONS_CHROMA_DIR.resolve()),
        SITUATIONS_CHROMA_COLLECTION,
    )
    return store.search(query=query, top_k=top_k, scenario=scenario, topic=topic, backend=backend)


def search_combined_knowledge(
    query: str,
    top_k: int = 6,
    scenario: Optional[str] = None,
    topic: Optional[str] = None,
    backend: str = "hybrid",
) -> List[dict]:
    """Search across AFAD rules, real survivor scenarios, and situational disaster contexts."""
    per_source_k = max(top_k, 1)
    sources = (
        ("afad_rule", search_afad_rules),
        ("real_survivor_scenario", search_real_scenarios),
        ("disaster_situation", search_disaster_situations),
    )
    merged: List[dict] = []
    for source_type, search_fn in sources:
        hits = search_fn(query=query, top_k=per_source_k, scenario=scenario, topic=topic, backend=backend)
        merged.extend({**h, "source_type": source_type} for h in hits)

    merged.sort(key=lambda item: item["score"], reverse=True)
    merged = merged[:top_k]
    for rank, item in enumerate(merged, start=1):
        item["rank"] = rank
    return merged


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Query LUNA AFAD, real-life scenario, and situational RAG vector databases."
    )
    parser.add_argument("query", type=str, help="Query text (Turkish or English)")
    parser.add_argument("--top-k", type=int, default=3, help="Number of results to return")
    parser.add_argument("--scenario", choices=["earthquake", "fire"], default=None)
    parser.add_argument("--topic", default=None)
    parser.add_argument("--backend", choices=["hybrid", "faiss", "chroma", "lexical"], default="hybrid")
    parser.add_argument(
        "--corpus",
        choices=["afad", "scenarios", "situations", "all"],
        default="afad",
        help="Which RAG corpus to search (default: afad)",
    )
    args = parser.parse_args()

    dispatch = {
        "afad": search_afad_rules,
        "scenarios": search_real_scenarios,
        "situations": search_disaster_situations,
        "all": search_combined_knowledge,
    }
    hits = dispatch[args.corpus](
        query=args.query,
        top_k=args.top_k,
        scenario=args.scenario,
        topic=args.topic,
        backend=args.backend,
    )
    print(json.dumps(hits, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
