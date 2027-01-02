"""Write evidence-backed sentences without a language model. This is the default composer."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from app.models import Product
from app.schemas.state import ShoppingState
from app.services.catalogue.fields import BY_KEY, fields_for
from app.services.catalogue.names import short_names
from app.services.catalogue.taxonomy import BY_CATEGORY
from app.services.rag.evidence import EvidenceSet
from app.services.retrieval.lexical import tokenize

Documents = dict[tuple[int, str], int]


@dataclass(frozen=True)
class Claim:
    text: str
    evidence_ids: tuple[str, ...]
    restates: bool = False  # only repeats values that a comparison table already shows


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
# The facts behind each preference. The first one this kind of product has is used.
PREFERENCE_FIELDS = {
    "battery": ("battery_mah", "battery_hours", "battery_capacity_mah"),
    "camera": ("main_camera_mp",),
    "performance": ("processor_tier",),
    "display": ("refresh_rate",),
    "lightweight": ("weight_g", "weight_kg"),
    "compact": ("width_cm", "depth_cm", "height_cm", "capacity_l"),
}
# What the number does not prove. Shown with the preference it qualifies.
CAVEATS = {
    "battery": "Capacity is not running time.",
    "camera": "Megapixels do not show photo quality, so they did not affect the order.",
}


def model_name(text: str) -> str:
    """ "iphone 11 pro" as it is usually written."""
    return " ".join("iPhone" if w == "iphone" else w[:1].upper() + w[1:] for w in text.split())


def _preference_keys(product: Product, preference: str) -> list[str]:
    """Which facts to show for a preference, or none if this kind of product has no such fact."""
    wanted = PREFERENCE_FIELDS[preference]
    usable = [f for f in fields_for(product) if f.key in wanted]
    listed = [f.key for f in usable if f.value(product) is not None]
    if preference == "compact":
        return listed or [f.key for f in usable][:1]
    return (listed or [f.key for f in usable])[:1]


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
    "battery_hours": (max, "has the longest stated battery time"),
    "battery_capacity_mah": (max, "has the largest listed battery"),
    "capacity_l": (max, "has the largest listed capacity"),
    "power_w": (max, "has the highest listed power"),
    "lumens": (max, "has the highest listed light output"),
    "max_load_kg": (max, "has the highest listed load"),
    "width_cm": (min, "is the narrowest"),
    "weight_kg": (min, "is the lightest"),
}
PHONE_DIRECTIONS = tuple(DIRECTIONS)[:6]
MAX_COMPARED = 6
LEAD_FACTS = 3


def _sentence(label: str, value: str, listed: bool) -> str:
    return f"{label}: {value}." if listed else f"{label} is not listed."


def recommendation_claims(
    product: Product,
    state: ShoppingState,
    evidence: EvidenceSet,
    documents: Documents,
    matched_words: Sequence[str] = (),
) -> list[Claim]:
    """Why this product is here: requirements it meets, then facts behind each preference."""
    claims: list[Claim] = []
    required = list(
        dict.fromkeys(
            [CONSTRAINT_FIELDS[k] for k in state.constraints.active() if k in CONSTRAINT_FIELDS]
            + list(state.constraints.attributes)
        )
    )
    if required:
        facts = [evidence.fact(product, key, documents) for key in required]
        listing = ", ".join(
            f"fits {model_name(state.constraints.attributes[f.field])}"
            if f.field == "compatible_with"
            else _requirement(f.label, f.value)
            for f in facts
        )
        claims.append(Claim(f"Meets your requirements: {listing}.", tuple(f.id for f in facts)))
    for preference in state.preferences:
        for key in _preference_keys(product, preference):
            fact = evidence.fact(product, key, documents)
            capacity = preference != "battery" or key == "battery_mah"
            caveat = (
                f" {CAVEATS[preference]}"
                if fact.listed and preference in CAVEATS and capacity
                else ""
            )
            claims.append(
                Claim(_sentence(fact.label, fact.value, fact.listed) + caveat, (fact.id,))
            )
    if matched_words and product.description:
        fact = evidence.features(product, documents, matched_words)
        claims.append(Claim(f"Listed features: {fact.value.rstrip('.')}.", (fact.id,)))
    if not claims and product.category != "phones":
        used = [f.key for f in fields_for(product) if f.key in _main_facts(product)]
        facts = [evidence.fact(product, key, documents) for key in used][:LEAD_FACTS]
        claims += [Claim(_sentence(f.label, f.value, f.listed), (f.id,)) for f in facts]
        if not claims and product.description:
            fact = evidence.features(product, documents, ("",))
            claims.append(Claim(f"The listing says: {fact.value}", (fact.id,)))
    if not claims:
        fact = evidence.fact(product, "price", documents)
        claims.append(Claim(_sentence(fact.label, fact.value, fact.listed), (fact.id,)))
    return claims


def _main_facts(product: Product) -> list[str]:
    """The listed facts that matter most for this category."""
    keys = BY_CATEGORY[product.category].attributes
    return [k for k in keys if BY_KEY[k].value(product) is not None]


def known_fields(fields: Sequence[str]) -> list[str]:
    """Fields that products other than phones can have."""
    return [k for k in fields if k in ("price", "availability") or BY_KEY[k].attribute]


def _answer_keys(product: Product, fields: Sequence[str]) -> list[str]:
    """Only facts this kind of product can have, so nobody is told a kettle's RAM is missing.

    Several names can mean one question: "battery" is hours for headphones.
    """
    if product.category == "phones":
        phone = {f.key for f in fields_for(product)}
        wanted = [k for k in fields if k in phone]
        return wanted or ["price", "ram_gb", "storage_gb", "battery_mah", "supports_5g"]
    if not fields:
        return _main_facts(product)[:5] or ["price"]
    possible = known_fields(fields)
    listed = [k for k in possible if BY_KEY[k].value(product) is not None]
    named = {BY_KEY[k].label for k in listed}
    usual = {f.key for f in fields_for(product)}
    missing = [k for k in possible if k not in listed and BY_KEY[k].label not in named]
    return listed or [k for k in missing if k in usual][:1] or missing[:1] or ["price"]


def answer_claims(
    products: Sequence[Product],
    fields: Sequence[str],
    evidence: EvidenceSet,
    documents: Documents,
    topic: str = "",
) -> list[Claim]:
    """Direct answers such as "does it have NFC?".

    `topic` is what was asked in the shopper's words. When no listed fact answers it, the
    listing's own text is searched and quoted, or the answer says it is not mentioned.
    """
    claims = []
    if not all(p.category == "phones" for p in products):
        fields = known_fields(fields)
    words = list(dict.fromkeys(tokenize(topic)))
    for product in products:
        answered = any(BY_KEY[k].value(product) is not None for k in _answer_keys(product, fields))
        if words and product.category != "phones" and not (fields and answered):
            fact = evidence.features(product, documents, words)
            said = set(tokenize(fact.value)) & set(words)
            if fact.listed and len(said) >= max(1, len(words) - 1):
                claims.append(Claim(f"The listing says: {fact.value}", (fact.id,)))
                continue
            if not fields:
                text = f"The listing for {product.title} does not mention that."
                claims.append(Claim(text, (fact.id,)))
                continue
        for key in _answer_keys(product, fields):
            fact = evidence.fact(product, key, documents)
            if not fact.listed:
                text = f"The catalogue does not list {fact.label} for {product.title}."
            elif BY_KEY[key].kind == "bool" and BY_KEY[key].attribute:
                text = f"{product.title}: {fact.label}: {fact.value}."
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


def _compared_keys(products: Sequence[Product], fields: Sequence[str]) -> list[str]:
    if all(p.category == "phones" for p in products):
        return [k for k in (fields or PHONE_DIRECTIONS) if k in BY_KEY and not BY_KEY[k].attribute]
    if fields:
        asked = [k for k in fields if k in ("price", "availability") or BY_KEY[k].attribute]
        known = [k for k in asked if any(BY_KEY[k].value(p) is not None for p in products)]
        return known or asked[:1]
    usual = dict.fromkeys(f.key for p in products for f in fields_for(p))
    skip = ("availability", "compatible_with", "listed_size", "model_number")
    known = [
        k for k in usual if k not in skip and any(BY_KEY[k].value(p) is not None for p in products)
    ]
    # Facts that every product lists say the most, so they come first.
    known.sort(key=lambda k: -sum(BY_KEY[k].value(p) is not None for p in products))
    return (["price"] if "price" not in known else []) + known[:MAX_COMPARED]


def comparison_claims(
    products: Sequence[Product],
    evidence: EvidenceSet,
    documents: Documents,
    fields: Sequence[str] = (),
) -> list[Claim]:
    """Only measurable differences, and only where every product lists the value."""
    claims: list[Claim] = []
    named = short_names(p.title for p in products)
    for key in _compared_keys(products, fields):
        facts = [evidence.fact(p, key, documents) for p in products]
        ids = tuple(f.id for f in facts)
        missing = [p for p, f in zip(products, facts, strict=True) if not f.listed]
        if missing:
            whom = (
                "any of them"
                if len(missing) == len(products)
                else " or ".join(named[p.title] for p in missing)
            )
            claims.append(
                Claim(
                    f"{facts[0].label} cannot be compared, because it is not listed for {whom}.",
                    ids,
                )
            )
            rest = [p for p in products if p not in missing]
            if len(rest) > 1:
                claims += comparison_claims(rest, evidence, documents, (key,))
            continue
        listing = ", ".join(
            f"{named[p.title]} {f.value}" for p, f in zip(products, facts, strict=True)
        )
        if len({f.value for f in facts}) == 1:
            if fields:
                claims.append(Claim(f"{facts[0].label} is the same: {facts[0].value}.", ids))
            continue
        if key not in DIRECTIONS:
            claims.append(Claim(f"{facts[0].label}: {listing}.", ids, restates=True))
            continue
        best, phrase = DIRECTIONS[key]
        values = [BY_KEY[key].value(p) for p in products]
        winners = [
            named[p.title] for p, v in zip(products, values, strict=True) if v == best(values)
        ]
        if len(winners) == 1:
            claims.append(Claim(f"{winners[0]} {phrase} ({listing}).", ids))
        else:
            claims.append(Claim(f"{facts[0].label}: {listing}.", ids, restates=True))
    return claims
