"""Reciprocal rank fusion (Cormack, Clarke and Büttcher, 2009).

Only ranks are combined. BM25 and cosine scores are on different scales, so adding them directly
would be meaningless. Keying by product id also removes duplicates.
"""

from __future__ import annotations

from collections.abc import Hashable, Sequence
from dataclasses import dataclass

RRF_K = 60
# Chosen on the ESCI train split. Scores changed little between 3 and 4, and the lower value keeps
# more say for exact words.
SEMANTIC_WEIGHT = 3.0


@dataclass
class Candidate:
    key: Hashable
    lexical_rank: int | None = None
    semantic_rank: int | None = None
    fusion_score: float = 0.0
    title_coverage: float = 0.0
    rerank_score: float = 0.0


def reciprocal_rank_fusion(
    lexical: Sequence[Hashable],
    semantic: Sequence[Hashable],
    k: int = RRF_K,
    lexical_weight: float = 1.0,
    semantic_weight: float = SEMANTIC_WEIGHT,
) -> list[Candidate]:
    found: dict[Hashable, Candidate] = {}
    for name, keys, weight in (
        ("lexical_rank", lexical, lexical_weight),
        ("semantic_rank", semantic, semantic_weight),
    ):
        for rank, key in enumerate(dict.fromkeys(keys), start=1):
            candidate = found.setdefault(key, Candidate(key))
            setattr(candidate, name, rank)
            candidate.fusion_score += weight / (k + rank)
    return sorted(found.values(), key=lambda c: (-c.fusion_score, str(c.key)))
