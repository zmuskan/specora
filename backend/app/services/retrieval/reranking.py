"""Second-stage ordering of fused candidates."""

from __future__ import annotations

import threading
from collections.abc import Callable, Collection, Sequence
from functools import lru_cache

import numpy as np

from app.services.retrieval.embeddings import load_onnx
from app.services.retrieval.fusion import Candidate
from app.services.retrieval.lexical import title_coverage

# Chosen on the ESCI train split with scripts/evaluate_retrieval.py --tune.
TITLE_WEIGHT = 0.2


def rerank_with_features(
    query: str,
    candidates: list[Candidate],
    title_of: Callable[[object], str | Collection[str]],
    title_weight: float = TITLE_WEIGHT,
) -> list[Candidate]:
    """Blend the normalised fusion score with how much of the query the title covers."""
    top = max((c.fusion_score for c in candidates), default=1.0)
    for candidate in candidates:
        candidate.title_coverage = title_coverage(query, title_of(candidate.key))
        candidate.rerank_score = (
            1 - title_weight
        ) * candidate.fusion_score / top + title_weight * candidate.title_coverage
    return sorted(candidates, key=lambda c: (-c.rerank_score, str(c.key)))


class CrossEncoder:
    """Optional. Reads the query and document together, which is slower but more precise."""

    def __init__(self, model: str, revision: str, cache_dir: str):
        self._args = (model, revision, cache_dir)
        self._loaded = None
        self._lock = threading.Lock()

    def scores(self, query: str, texts: Sequence[str], batch_size: int = 16) -> np.ndarray:
        with self._lock:
            if self._loaded is None:
                self._loaded = load_onnx(*self._args)
        session, tokenizer, names = self._loaded
        output = []
        for start in range(0, len(texts), batch_size):
            encodings = tokenizer.encode_batch(
                [(query, text) for text in texts[start : start + batch_size]]
            )
            feed = {
                "input_ids": np.array([e.ids for e in encodings], dtype=np.int64),
                "attention_mask": np.array([e.attention_mask for e in encodings], dtype=np.int64),
                "token_type_ids": np.array([e.type_ids for e in encodings], dtype=np.int64),
            }
            result = session.run(None, {k: v for k, v in feed.items() if k in names})[0]
            output.append(result.reshape(-1))
        return np.concatenate(output) if output else np.zeros(0)


@lru_cache
def get_cross_encoder(model: str, revision: str, cache_dir: str) -> CrossEncoder:
    return CrossEncoder(model, revision, cache_dir)


def rerank_with_cross_encoder(
    query: str,
    candidates: list[Candidate],
    text_of: Callable[[object], str],
    encoder: CrossEncoder,
    depth: int = 30,
) -> list[Candidate]:
    """Reorder the first `depth` candidates; the rest keep their fused order below them."""
    head, tail = candidates[:depth], candidates[depth:]
    for candidate, score in zip(
        head, encoder.scores(query, [text_of(c.key) for c in head]), strict=True
    ):
        candidate.rerank_score = float(1 / (1 + np.exp(-score)))
    return sorted(head, key=lambda c: (-c.rerank_score, str(c.key))) + tail
