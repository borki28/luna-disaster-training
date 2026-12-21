"""Local ONNX multilingual embedding helper for LUNA AFAD RAG pipeline.

Uses `Xenova/multilingual-e5-small` (384-d quantized INT8 ONNX) with
`onnxruntime` and `tokenizers`, requiring no PyTorch installation.
"""

from __future__ import annotations

from typing import List, Sequence
import numpy as np

MODEL_REPO_ID = "Xenova/multilingual-e5-small"
ONNX_FILENAME = "onnx/model_quantized.onnx"
TOKENIZER_FILENAME = "tokenizer.json"
EMBEDDING_DIM = 384


class EmbeddingModelUnavailableError(RuntimeError):
    """Raised when the ONNX embedding model cannot be loaded locally or downloaded."""


class MultilingualE5Embedder:
    """Thread-safe lazy wrapper around multilingual-e5-small ONNX inference."""

    def __init__(self, repo_id: str = MODEL_REPO_ID, max_length: int = 512) -> None:
        self.repo_id = repo_id
        self.max_length = max_length
        self._session = None
        self._tokenizer = None
        self._input_names: set[str] = set()

    def _ensure_loaded(self) -> None:
        if self._session is not None and self._tokenizer is not None:
            return
        try:
            import onnxruntime as ort
            from huggingface_hub import hf_hub_download
            from tokenizers import Tokenizer
        except Exception as exc:
            raise EmbeddingModelUnavailableError(f"Missing ONNX/HF dependencies: {exc}") from exc

        try:
            model_path = hf_hub_download(
                repo_id=self.repo_id,
                filename=ONNX_FILENAME,
                local_files_only=True,
            )
            tok_path = hf_hub_download(
                repo_id=self.repo_id,
                filename=TOKENIZER_FILENAME,
                local_files_only=True,
            )
        except Exception:
            try:
                model_path = hf_hub_download(repo_id=self.repo_id, filename=ONNX_FILENAME)
                tok_path = hf_hub_download(repo_id=self.repo_id, filename=TOKENIZER_FILENAME)
            except Exception as exc:
                raise EmbeddingModelUnavailableError(
                    f"Could not load {self.repo_id} locally or from Hugging Face: {exc}"
                ) from exc

        raw_tok = Tokenizer.from_file(tok_path)
        self._tokenizer = (
            raw_tok.compile()
            if hasattr(raw_tok, "compile") and not hasattr(raw_tok, "encode_batch")
            else raw_tok
        )
        self._session = ort.InferenceSession(model_path, providers=["CPUExecutionProvider"])
        self._input_names = {inp.name for inp in self._session.get_inputs()}

    def encode(self, texts: Sequence[str], prefix: str = "passage: ", batch_size: int = 32) -> np.ndarray:
        """Encode strings into L2-normalized float32 embeddings of shape (N, 384)."""
        if not texts:
            return np.zeros((0, EMBEDDING_DIM), dtype=np.float32)

        self._ensure_loaded()
        assert self._tokenizer is not None and self._session is not None

        prefixed = [f"{prefix}{t}" if prefix and not t.startswith(prefix) else t for t in texts]
        batches: List[np.ndarray] = []

        for start in range(0, len(prefixed), batch_size):
            batch = prefixed[start : start + batch_size]
            encs = self._tokenizer.encode_batch(batch)
            seq_len = min(self.max_length, max(len(e.ids) for e in encs))
            input_ids = np.ones((len(encs), seq_len), dtype=np.int64)
            attention_mask = np.zeros((len(encs), seq_len), dtype=np.int64)

            for idx, enc in enumerate(encs):
                ids = list(enc.ids[:seq_len])
                mask = list(enc.attention_mask[:seq_len])
                if len(ids) == seq_len and len(enc.ids) > seq_len and ids[-1] != 2:
                    ids[-1] = 2
                input_ids[idx, : len(ids)] = ids
                attention_mask[idx, : len(mask)] = mask

            feeds = {"input_ids": input_ids, "attention_mask": attention_mask}
            if "token_type_ids" in self._input_names:
                feeds["token_type_ids"] = np.zeros_like(input_ids, dtype=np.int64)

            hidden = self._session.run(None, feeds)[0]
            mask_f = attention_mask[..., None].astype(np.float32)
            pooled = (hidden * mask_f).sum(axis=1) / np.clip(mask_f.sum(axis=1), 1e-9, None)
            norms = np.linalg.norm(pooled, axis=1, keepdims=True)
            batches.append((pooled / np.clip(norms, 1e-9, None)).astype(np.float32))

        return np.vstack(batches)


_DEFAULT_EMBEDDER = MultilingualE5Embedder()


def embed_passages(texts: Sequence[str], batch_size: int = 32) -> np.ndarray:
    return _DEFAULT_EMBEDDER.encode(texts, prefix="passage: ", batch_size=batch_size)


def embed_queries(texts: Sequence[str]) -> np.ndarray:
    return _DEFAULT_EMBEDDER.encode(texts, prefix="query: ", batch_size=16)
