"""Find product names inside a sentence without reading every title each time."""

from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Iterable

from app.services.catalogue.fields import normalize_text

MIN_WORDS = 2


class ProductNames:
    """Titles indexed by their first two words. One-word titles are too ordinary to recognise."""

    def __init__(self, titles: Iterable[str]):
        self._by_start: dict[tuple[str, str], list[str]] = defaultdict(list)
        for name in {normalize_text(t) for t in titles}:
            words = name.split()
            if len(words) >= MIN_WORDS:
                self._by_start[words[0], words[1]].append(name)

    @classmethod
    def of(cls, titles: ProductNames | Iterable[str]) -> ProductNames:
        return titles if isinstance(titles, ProductNames) else cls(titles)

    def mentioned(self, normalized: str) -> set[str]:
        words = normalized.split()
        text = f" {normalized} "
        return {
            name
            for start in zip(words, words[1:], strict=False)
            for name in self._by_start.get(start, ())
            if f" {name} " in text
        }


BREAK = re.compile(r"\s*(?:,|\(|\||;| [-\u2013\u2014] )")
SHORT_LENGTH = 24


def short_name(title: str) -> str:
    """The title up to the first break that leaves a usable name."""
    for found in BREAK.finditer(title):
        if found.start() >= SHORT_LENGTH:
            return title[: found.start()]
    return title


def short_names(titles: Iterable[str]) -> dict[str, str]:
    """A short name for each title, or the whole title where two would read the same."""
    titles = list(dict.fromkeys(titles))
    short = {t: short_name(t) for t in titles}
    taken = [normalize_text(s) for s in short.values()]
    return {t: s if taken.count(normalize_text(s)) == 1 else t for t, s in short.items()}
