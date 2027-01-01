"""Shape products for the API."""

from __future__ import annotations

import re

from app.models import Product
from app.schemas.api import (
    ClaimItem,
    EvidenceItem,
    GroundedAnswer,
    ProductCard,
    ProductDetail,
    SpecValue,
)
from app.services.catalogue.fields import BY_KEY, FIELDS, NOT_LISTED, format_inr
from app.services.rag.evidence import EvidenceSet
from app.services.rag.generation import Answer

CARD_FIELDS = (
    "ram_gb",
    "storage_gb",
    "battery_mah",
    "refresh_rate",
    "supports_5g",
    "supports_nfc",
    "weight_g",
    "water_resistance",
)


def spec(product: Product, key: str) -> SpecValue:
    shown = BY_KEY[key].display(product)
    return SpecValue(key=key, label=BY_KEY[key].label, value=shown, listed=shown != NOT_LISTED)


def lead_feature(description: str | None, limit: int = 60) -> str | None:
    first = re.split(r"[;.\n]", description or "", maxsplit=1)[0].strip()
    return first if 0 < len(first) <= limit else None


def card(product: Product) -> ProductCard:
    return ProductCard(
        id=product.external_product_id,
        title=product.title,
        brand=product.brand,
        price=float(product.price) if product.price is not None else None,
        price_display=(
            format_inr(product.price) if product.price is not None else "Price not listed"
        ),
        availability=product.availability,
        image_url=product.image_url,
        lead_feature=lead_feature(product.description),
        highlights=[spec(product, key) for key in CARD_FIELDS],
    )


def detail(
    product: Product, related: list[Product], strengths: list[str], considerations: list[str]
) -> ProductDetail:
    return ProductDetail(
        **card(product).model_dump(),
        description=product.description,
        specifications=[spec(product, f.key) for f in FIELDS if f.key != "price"],
        other_attributes={k: str(v) for k, v in product.spec.additional_attributes.items()},
        source=product.source,
        source_record=f"{product.external_product_id}, row {product.source_row}",
        strengths=strengths,
        considerations=considerations,
        related=[card(p) for p in related],
    )


def grounded(answer: Answer, evidence: EvidenceSet) -> GroundedAnswer:
    cited = {i for c in answer.claims for i in c.evidence_ids}
    return GroundedAnswer(
        text=answer.text,
        claims=[ClaimItem(text=c.text, evidence=list(c.evidence_ids)) for c in answer.claims],
        evidence=[
            EvidenceItem(
                id=e.id,
                product_id=e.product_id,
                product_name=e.product_name,
                field=e.field,
                label=e.label,
                value=e.value,
                source=e.source,
                source_record=e.source_record,
                document_id=e.document_id,
            )
            for e in evidence.items
            if e.id in cited
        ],
        generated_by=answer.generated_by,
    )
