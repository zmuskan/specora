"""Shape products for the API."""

from __future__ import annotations

import re
from collections.abc import Sequence

from app.models import Product
from app.schemas.api import (
    ClaimItem,
    EvidenceItem,
    GroundedAnswer,
    ProductCard,
    ProductDetail,
    ProductImage,
    SourceInfo,
    SpecValue,
)
from app.services.catalogue.fields import BY_KEY, NOT_LISTED, fields_for, format_inr
from app.services.catalogue.kinds import BY_KIND
from app.services.catalogue.sources import DataSource, source
from app.services.catalogue.taxonomy import BY_CATEGORY
from app.services.rag.evidence import EvidenceSet, source_record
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
    first = re.split(r"[;\n]|\.(?!\d)", description or "", maxsplit=1)[0].strip()
    return first if 0 < len(first) <= limit else None


CARD_LIMIT = 4


def highlights(product: Product, first: Sequence[str] = ()) -> list[SpecValue]:
    """Phones always show the same facts. Other products show the first few they list.

    `first` names the facts a shopper asked about or sorted by, so a card shows what put it there.
    """
    if product.category == "phones":
        return [spec(product, key) for key in CARD_FIELDS]
    known = [
        spec(product, key)
        for key in dict.fromkeys([*first, *BY_CATEGORY[product.category].attributes])
    ]
    return [value for value in known if value.listed][:CARD_LIMIT]


def source_info(found: DataSource) -> SourceInfo:
    return SourceInfo(
        **{name: getattr(found, name) for name in SourceInfo.model_fields if name != "key"},
        key=found.key,
    )


def card(product: Product, first: Sequence[str] = ()) -> ProductCard:
    kind = BY_KIND.get(product.kind or "")
    return ProductCard(
        id=product.external_product_id,
        title=product.title,
        name=product.model_name,
        brand=product.brand,
        category=product.category,
        category_label=BY_CATEGORY[product.category].label,
        kind=product.kind,
        kind_label=kind.noun if kind else None,
        price=float(product.price) if product.price is not None else None,
        price_display=(
            format_inr(product.price) if product.price is not None else "Price not listed"
        ),
        availability=product.availability,
        image_url=product.image_url,
        image_count=len(product.images or []),
        lead_feature=lead_feature(product.description),
        highlights=highlights(product, first),
    )


def detail(
    product: Product,
    related: list[Product],
    strengths: list[str],
    considerations: list[str],
    versions: Sequence[Product] = (),
    grouped_listings: int = 1,
) -> ProductDetail:
    return ProductDetail(
        **card(product).model_dump(),
        images=[
            ProductImage(url=i["url"], width=i.get("width"), height=i.get("height"))
            for i in product.images or []
        ],
        description=product.description,
        features=[line for line in (product.description or "").split("\n") if line.strip()],
        specifications=[spec(product, f.key) for f in fields_for(product) if f.key != "price"],
        other_attributes={
            k: str(v)
            for k, v in (product.spec.additional_attributes if product.spec else {}).items()
        },
        source=product.source,
        source_record=source_record(product),
        source_url=product.source_url,
        source_info=source_info(source(product.source)),
        attribute_sources=product.attribute_sources or {},
        grouped_listings=grouped_listings,
        strengths=strengths,
        considerations=considerations,
        versions=[card(p) for p in versions],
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
