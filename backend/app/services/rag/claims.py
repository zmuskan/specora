"""Write evidence-backed sentences without a language model. This is the default composer."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from app.models import Product
from app.schemas.state import ShoppingState
from app.services.catalogue.fields import BY_KEY
from app.services.rag.evidence import EvidenceSet

Documents = dict[tuple[int, str], int]


@dataclass(frozen=True)
class Claim:
    text: str
    evidence_ids: tuple[str, ...]


CONSTRAINT_FIELDS = {
    "max_price": "price",
    "min_price": "price",
    "min_ram_gb": "ram_gb",
    "min_storage_gb": "storage_gb",
    "min_battery_mah": "battery_mah",
    "min_refresh_rate": "refresh_rate",
    "min_main_camera_mp": "main_camera_mp",
    "max_weight_g": "weight_g",
    "supports_5g": "supports_5g",
    "supports_nfc": "supports_nfc",
    "wireless_charging": "wireless_charging",
    "dual_sim": "dual_sim",
    "water_resistance": "water_resistance",
    "in_stock": "availability",
}
PREFERENCE_FIELDS = {
    "battery": "battery_mah",
    "camera": "main_camera_mp",
    "performance": "processor_tier",
    "display": "refresh_rate",
    "lightweight": "weight_g",
}
# What the number does not prove. Shown with the preference it qualifies.
CAVEATS = {
    "battery": "Capacity is not running time.",
    "camera": "Megapixels do not show photo quality, so they did not affect the order.",
}


def _requirement(label: str, value: str) -> str:
    """One met requirement in words: "has 5G", or "RAM 8 GB"."""
    if value in ("Yes", "No"):
        return f"{'has' if value == 'Yes' else 'does not have'} {label}"
    return f"{label} {value}"


# For comparison: which direction is usually wanted, and how to say it.
DIRECTIONS = {
    "price": (min, "has the lowest price"),
    "ram_gb": (max, "has the most RAM"),
    "storage_gb": (max, "has the most storage"),
    "battery_mah": (max, "has the largest listed battery"),
    "refresh_rate": (max, "has the highest refresh rate"),
    "weight_g": (min, "is the lightest"),
}


def _sentence(label: str, value: str, listed: bool) -> str:
    return f"{label}: {value}." if listed else f"{label} is not listed."


def recommendation_claims(
    product: Product,
    state: ShoppingState,
    evidence: EvidenceSet,
    documents: Documents,
    matched_words: Sequence[str] = (),
) -> list[Claim]:
    """Why this phone is here: requirements it meets, then facts behind each preference."""
    claims: list[Claim] = []
    required = list(
        dict.fromkeys(
            CONSTRAINT_FIELDS[key] for key in state.constraints.active() if key in CONSTRAINT_FIELDS
        )
    )
    if required:
        facts = [evidence.fact(product, key, documents) for key in required]
        listing = ", ".join(_requirement(f.label, f.value) for f in facts)
        claims.append(Claim(f"Meets your requirements: {listing}.", tuple(f.id for f in facts)))
    for preference in state.preferences:
        fact = evidence.fact(product, PREFERENCE_FIELDS[preference], documents)
        caveat = f" {CAVEATS[preference]}" if fact.listed and preference in CAVEATS else ""
        claims.append(Claim(_sentence(fact.label, fact.value, fact.listed) + caveat, (fact.id,)))
    if matched_words and product.description:
        fact = evidence.features(product, documents)
        claims.append(Claim(f"Listed features: {fact.value.rstrip('.')}.", (fact.id,)))
    if not claims:
        fact = evidence.fact(product, "price", documents)
        claims.append(Claim(_sentence(fact.label, fact.value, fact.listed), (fact.id,)))
    return claims


def answer_claims(
    products: Sequence[Product],
    fields: Sequence[str],
    evidence: EvidenceSet,
    documents: Documents,
) -> list[Claim]:
    """Direct answers such as "does it have NFC?"."""
    keys = list(fields) or ["price", "ram_gb", "storage_gb", "battery_mah", "supports_5g"]
    claims = []
    for product in products:
        for key in keys:
            fact = evidence.fact(product, key, documents)
            if not fact.listed:
                text = f"The catalogue does not list {fact.label} for {product.title}."
            elif BY_KEY[key].kind == "bool":
                verb = "has" if fact.value == "Yes" else "does not have"
                text = f"{product.title} {verb} {fact.label}."
            else:
                text = f"{product.title}: {fact.label} {fact.value}."
            claims.append(Claim(text, (fact.id,)))
            if key in ("battery_mah", "main_camera_mp") and fact.listed and fields:
                caveat = (
                    CAVEATS["battery"]
                    if key == "battery_mah"
                    else ("Megapixels do not show photo quality.")
                )
                claims.append(Claim(caveat, (fact.id,)))
    return claims


def comparison_claims(
    products: Sequence[Product],
    evidence: EvidenceSet,
    documents: Documents,
    fields: Sequence[str] = (),
) -> list[Claim]:
    """Only measurable differences, and only where every phone lists the value."""
    claims: list[Claim] = []
    for key in [k for k in (fields or DIRECTIONS) if k in DIRECTIONS or k in BY_KEY]:
        facts = [evidence.fact(p, key, documents) for p in products]
        ids = tuple(f.id for f in facts)
        missing = [p.title for p, f in zip(products, facts, strict=True) if not f.listed]
        if missing:
            claims.append(
                Claim(
                    f"{facts[0].label} cannot be compared, because it is not listed for "
                    f"{' or '.join(missing)}.",
                    ids,
                )
            )
            continue
        listing = ", ".join(f"{p.title} {f.value}" for p, f in zip(products, facts, strict=True))
        if len({f.value for f in facts}) == 1:
            if fields:
                claims.append(Claim(f"{facts[0].label} is the same: {facts[0].value}.", ids))
            continue
        if key not in DIRECTIONS:
            claims.append(Claim(f"{facts[0].label}: {listing}.", ids))
            continue
        best, phrase = DIRECTIONS[key]
        values = [BY_KEY[key].value(p) for p in products]
        winners = [p.title for p, v in zip(products, values, strict=True) if v == best(values)]
        if len(winners) == 1:
            claims.append(Claim(f"{winners[0]} {phrase} ({listing}).", ids))
        else:
            claims.append(Claim(f"{facts[0].label}: {listing}.", ids))
    return claims
