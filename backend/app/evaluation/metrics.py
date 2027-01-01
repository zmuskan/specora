"""Ranking metrics. Gains and relevance are passed in, so the mapping is visible to the caller."""

from __future__ import annotations

import math
import random
from collections.abc import Mapping, Sequence


def precision_at(ranked: Sequence[str], relevant: set[str], k: int) -> float:
    return sum(item in relevant for item in ranked[:k]) / k


def recall_at(ranked: Sequence[str], relevant: set[str], k: int) -> float:
    return sum(item in relevant for item in ranked[:k]) / len(relevant) if relevant else 0.0


def reciprocal_rank_at(ranked: Sequence[str], relevant: set[str], k: int) -> float:
    for rank, item in enumerate(ranked[:k], start=1):
        if item in relevant:
            return 1 / rank
    return 0.0


def ndcg_at(ranked: Sequence[str], gains: Mapping[str, float], k: int) -> float:
    def dcg(values: Sequence[float]) -> float:
        return sum(gain / math.log2(rank + 1) for rank, gain in enumerate(values, start=1))

    ideal = dcg(sorted(gains.values(), reverse=True)[:k])
    return dcg([gains.get(item, 0.0) for item in ranked[:k]]) / ideal if ideal else 0.0


def bootstrap_interval(values: Sequence[float], rounds: int = 2000, seed: int = 0) -> list[float]:
    """95% percentile interval for the mean, resampling queries."""
    pick = random.Random(seed)  # noqa: S311
    means = sorted(sum(pick.choices(values, k=len(values))) / len(values) for _ in range(rounds))
    return [means[int(0.025 * rounds)], means[int(0.975 * rounds)]]
