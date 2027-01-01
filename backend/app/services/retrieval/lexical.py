"""BM25 over searchable documents (Robertson and Zaragoza formulation, k1 1.2, b 0.75)."""

from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from collections.abc import Collection, Hashable, Iterable, Sequence

TOKEN = re.compile(r"[a-z0-9]+")
STOPWORDS = frozenset(
    "a an and are as at be by for from has have i in is it its me my of on or that the this to "
    "with you your".split()
)
# Different spellings of the same thing in shopping queries.
SYNONYMS = {
    "smartphone": "phone",
    "smartphones": "phone",
    "phones": "phone",
    "cellphone": "phone",
    "cellphones": "phone",
    "mobiles": "phone",
    "mobile": "phone",
    "handset": "phone",
    "photos": "photo",
    "photography": "photo",
    "pictures": "photo",
    "selfies": "selfie",
    "gaming": "game",
    "games": "game",
    "cameras": "camera",
    "pluse": "plus",
    "earbuds": "earbud",
    "waterproof": "water",
    "headphone": "headphones",
    "earphone": "earphones",
    "sofas": "sofa",
    "couch": "sofa",
    "couches": "sofa",
    "shelves": "shelf",
    "grey": "gray",
    "colour": "color",
    "wooden": "wood",
}


def singular(word: str) -> str:
    """ "lamps" and "lamp" are one word. Both sides are folded alike, so odd results do no harm."""
    if len(word) > 4 and word.endswith(("ches", "shes", "sses", "xes")):
        return word[:-2]
    if len(word) > 3 and word.endswith("s") and not word.endswith(("ss", "us", "is")):
        return word[:-1]
    return word


def tokenize(text: str) -> list[str]:
    """Words and digits. "8GB" and "8 GB" give the same tokens, and so do "S 10" and "S10"."""
    text = text.lower()
    text = re.sub(r"(\d)\s*(gb|tb|mah|mp|hz)\b", r"\1 \2", text)
    return [singular(SYNONYMS.get(t, t)) for t in TOKEN.findall(text) if t not in STOPWORDS]


class BM25Index:
    """Documents are grouped: a group (a product) scores as its best document."""

    def __init__(self, documents: Iterable[tuple[Hashable, str]], k1: float = 1.2, b: float = 0.75):
        self.groups: list[Hashable] = []
        lengths: list[int] = []
        postings: dict[str, list[tuple[int, int]]] = defaultdict(list)
        for index, (group, text) in enumerate(documents):
            counts = Counter(tokenize(text))
            self.groups.append(group)
            lengths.append(sum(counts.values()))
            for token, count in counts.items():
                postings[token].append((index, count))
        total = len(lengths)
        average = (sum(lengths) / total) if total else 1.0
        self._weights: dict[str, list[tuple[int, float]]] = {}
        for token, entries in postings.items():
            idf = math.log(1 + (total - len(entries) + 0.5) / (len(entries) + 0.5))
            self._weights[token] = [
                (i, idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * lengths[i] / average)))
                for i, tf in entries
            ]

    def search(
        self, query: str, limit: int, allowed: set | None = None
    ) -> list[tuple[Hashable, float]]:
        scores: dict[int, float] = defaultdict(float)
        for token, count in Counter(tokenize(query)).items():
            for index, weight in self._weights.get(token, ()):
                if allowed is None or self.groups[index] in allowed:
                    scores[index] += weight * count
        best: dict[Hashable, float] = {}
        for index, score in scores.items():
            group = self.groups[index]
            best[group] = max(best.get(group, 0.0), score)
        return sorted(best.items(), key=lambda item: (-item[1], str(item[0])))[:limit]

    def knows(self, query: str) -> bool:
        return any(token in self._weights for token in tokenize(query))


def title_coverage(query: str, title: str | Collection[str]) -> float:
    """Share of the query's words that appear in the title. Generic words do not count."""
    words: Sequence[str] = [t for t in dict.fromkeys(tokenize(query)) if t != "phone"]
    if not words:
        return 0.0
    present = set(tokenize(title)) if isinstance(title, str) else title
    return sum(w in present for w in words) / len(words)
