"""Sentence embeddings behind a small interface, run with ONNX Runtime on the CPU."""

from __future__ import annotations

import os
import threading
from functools import lru_cache
from pathlib import Path
from typing import Protocol

import numpy as np

from app.core.config import Settings, get_settings

# Changing how text is prepared changes the vectors, so it is part of the stored version.
PREPROCESSING_VERSION = "cls-l2-256-v1"
MAX_TOKENS = 256
QUERY_PREFIX = {
    "BAAI/bge-small-en-v1.5": "Represent this sentence for searching relevant passages: "
}


class EmbeddingUnavailable(RuntimeError):
    """The model could not be loaded. Callers fall back to lexical retrieval."""


class EmbeddingProvider(Protocol):
    model: str
    version: str

    def embed_documents(self, texts: list[str]) -> np.ndarray: ...

    def embed_query(self, text: str) -> np.ndarray: ...


def download_model(model: str, revision: str, cache_dir: str) -> Path:
    # Plain HTTPS works behind proxies and allow-lists that block the Xet transfer service.
    os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
    from huggingface_hub import snapshot_download

    return Path(
        snapshot_download(
            model,
            revision=revision,
            cache_dir=cache_dir,
            allow_patterns=["onnx/model.onnx", "tokenizer.json", "config.json"],
        )
    )


def load_onnx(model: str, revision: str, cache_dir: str):
    """Return (session, tokenizer, input names), downloading the pinned revision if needed."""
    import onnxruntime
    from tokenizers import Tokenizer

    onnxruntime.set_default_logger_severity(3)
    folder = download_model(model, revision, cache_dir)
    session = onnxruntime.InferenceSession(
        str(folder / "onnx" / "model.onnx"), providers=["CPUExecutionProvider"]
    )
    tokenizer = Tokenizer.from_file(str(folder / "tokenizer.json"))
    tokenizer.enable_truncation(MAX_TOKENS)
    tokenizer.enable_padding()
    return session, tokenizer, {node.name for node in session.get_inputs()}


def run_onnx(session, encodings, names: set[str]) -> np.ndarray:
    feed = {
        "input_ids": np.array([e.ids for e in encodings], dtype=np.int64),
        "attention_mask": np.array([e.attention_mask for e in encodings], dtype=np.int64),
        "token_type_ids": np.array([e.type_ids for e in encodings], dtype=np.int64),
    }
    return session.run(None, {k: v for k, v in feed.items() if k in names})[0]


class OnnxEmbeddingProvider:
    def __init__(self, model: str, revision: str, cache_dir: str):
        self.model, self.revision, self.cache_dir = model, revision, cache_dir
        self.version = f"{revision[:12]}:{PREPROCESSING_VERSION}"
        self._loaded = None
        self._lock = threading.Lock()

    def _load(self):
        with self._lock:
            if self._loaded is None:
                try:
                    self._loaded = load_onnx(self.model, self.revision, self.cache_dir)
                except Exception as error:
                    raise EmbeddingUnavailable(f"Could not load {self.model}") from error
            return self._loaded

    def embed_documents(self, texts: list[str], batch_size: int = 32) -> np.ndarray:
        session, tokenizer, names = self._load()
        # Similar lengths together, so short texts are not padded to the longest one.
        order = sorted(range(len(texts)), key=lambda i: len(texts[i]))
        output: np.ndarray | None = None
        for start in range(0, len(order), batch_size):
            batch = order[start : start + batch_size]
            hidden = run_onnx(session, tokenizer.encode_batch([texts[i] for i in batch]), names)
            vectors = hidden[:, 0]  # BGE uses the first token's vector
            vectors = vectors / np.linalg.norm(vectors, axis=1, keepdims=True)
            if output is None:
                output = np.zeros((len(texts), vectors.shape[1]), dtype=np.float32)
            output[batch] = vectors
        return output if output is not None else np.zeros((0, 0), dtype=np.float32)

    def embed_query(self, text: str) -> np.ndarray:
        return self.embed_documents([QUERY_PREFIX.get(self.model, "") + text])[0]


@lru_cache
def _cached(model: str, revision: str, cache_dir: str) -> OnnxEmbeddingProvider:
    return OnnxEmbeddingProvider(model, revision, cache_dir)


def get_embedding_provider(settings: Settings | None = None) -> EmbeddingProvider | None:
    settings = settings or get_settings()
    if settings.embedding_provider == "none":
        return None
    return _cached(settings.embedding_model, settings.embedding_revision, settings.model_cache_dir)
