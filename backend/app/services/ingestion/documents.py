"""Build searchable documents from catalogue fields. Every document names its source record.

Specifications are short and only make sense together, so each product's specification summary is
one chunk. Only a long description is split, on sentence boundaries, and each part repeats the
product title so it is never separated from its product.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from typing import Any

from app.models import Product
from app.services.catalogue.fields import NOT_LISTED, fields_for
from app.services.catalogue.kinds import BY_KIND
from app.services.catalogue.taxonomy import BY_CATEGORY
from app.services.ingestion.guides import GUIDES

DOCUMENT_VERSION = "1"
MAX_CHUNK_WORDS = 120

OVERVIEW, SPECIFICATIONS, GUIDE = "overview", "specifications", "guide"
COMPATIBILITY = "compatibility"


@dataclass
class Document:
    document_type: str
    content: str
    source: str
    source_reference: str
    chunk_index: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def content_hash(self) -> str:
        return hashlib.sha256(f"{DOCUMENT_VERSION}\n{self.content}".encode()).hexdigest()


def split_description(text: str, limit: int = MAX_CHUNK_WORDS) -> list[str]:
    chunks: list[str] = []
    current: list[str] = []
    for sentence in re.split(r"(?<=[.!?;])\s+|\n+", text.strip()):
        words = sentence.split()
        if current and len(current) + len(words) > limit:
            chunks.append(" ".join(current))
            current = []
        current += words
    return [*chunks, " ".join(current)] if current else chunks


def product_documents(product: Product) -> list[Document]:
    return _phone_documents(product) if product.category == "phones" else _documents(product)


def _documents(product: Product) -> list[Document]:
    """Overview, specifications and compatibility for any category.

    Only the first overview part is embedded. It names the product, its kind and its main
    features, and one vector per product keeps the meaning search exact and quick.
    """
    reference = f"{product.source}:{product.external_product_id}"
    shelf = BY_CATEGORY[product.category].label
    kind = BY_KIND[product.kind].noun if product.kind else ""
    heading = f"{product.title}. {shelf}{f', {kind}' if kind else ''}."
    parts = split_description(product.description) if product.description else [""]
    documents = [
        Document(
            OVERVIEW,
            f"{heading if index == 0 else product.title + '.'} {part}".strip(),
            product.source,
            reference,
            index,
            {
                "fields": ["title", "brand", "category", *(["description"] if part else [])],
                **({} if index == 0 else {"embed": False}),
            },
        )
        for index, part in enumerate(parts)
    ]
    fits = (product.attributes or {}).get("compatible_with")
    known = [(f, f.display(product)) for f in fields_for(product) if f.key != "compatible_with"]
    known = [(f, shown) for f, shown in known if shown != NOT_LISTED]
    documents.append(
        Document(
            SPECIFICATIONS,
            f"{product.title}. " + " ".join(f"{f.label}: {shown}." for f, shown in known),
            product.source,
            reference,
            0,
            {"fields": [f.key for f, _ in known], "embed": False},
        )
    )
    if fits:
        documents.append(
            Document(
                COMPATIBILITY,
                f"{product.title}. Fits: {fits}.",
                product.source,
                reference,
                0,
                {"fields": ["compatible_with"], "embed": False},
            )
        )
    return documents


def _phone_documents(product: Product) -> list[Document]:
    reference = f"{product.source}:{product.external_product_id}"
    heading = product.title
    if not heading.lower().startswith(product.brand.lower()):
        heading = f"{product.brand} {heading}"

    parts = split_description(product.description) if product.description else [""]
    documents = [
        Document(
            OVERVIEW,
            f"{heading}. {part}".strip() if part else f"{heading}.",
            product.source,
            reference,
            index,
            {"fields": ["title", "brand", *(["description"] if part else [])]},
        )
        for index, part in enumerate(parts)
    ]
    known = [(f, f.display(product)) for f in fields_for(product)]
    known = [(f, shown) for f, shown in known if shown != NOT_LISTED]
    documents.append(
        Document(
            SPECIFICATIONS,
            f"{heading}. " + " ".join(f"{f.label}: {shown}." for f, shown in known),
            product.source,
            reference,
            0,
            {"fields": [f.key for f, _ in known]},
        )
    )
    return documents


def guide_documents() -> list[Document]:
    return [
        Document(
            GUIDE,
            f"{guide.title}. {guide.text}",
            "specora-guide",
            f"specora-guide:{guide.key}",
            0,
            {"title": guide.title, "terms": list(guide.terms), "basis": guide.basis},
        )
        for guide in GUIDES
    ]
