"""Reject any sentence its citations do not support. Applied to every answer, whoever wrote it."""

from __future__ import annotations

import re
from collections.abc import Collection, Sequence

from app.services.catalogue.fields import BY_KEY, normalize_text
from app.services.catalogue.names import ProductNames, short_name
from app.services.rag.claims import Claim
from app.services.rag.evidence import Evidence

NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")
NEGATION = re.compile(
    r"\b(?:no|not|without|lacks?|cannot|does ?n[o']t|isn't|unlisted|unknown)\b", re.I
)

# Things the catalogue has no evidence for, whatever is cited.
UNSUPPORTED = re.compile(
    r"\b(?:benchmarks?|antutu|geekbench|hours?|all[- ]day|lasts?|lasting|reviews?|ratings?|stars?|"
    r"discounts?|offers?|deals?|sale|best[- ]selling|popular|trending|durable|reliable|"
    r"stunning|excellent|superb|amazing|great|outstanding|impressive|perfect|battery life|"
    r"(?:good|better|best|sharp(?:er)?|clear(?:er)?) "
    r"(?:camera|photos?|pictures?|display|screen|performance|quality)|"
    r"(?:camera|photo|picture|image) quality is|free (?:delivery|shipping)|guarantee[ds]?)\b",
    re.I,
)
# Words that need their own field cited.
# A feature has one name in every category but is stored under the field that category uses.
SAME_FEATURE = {"water_resistance": {"water_resistance", "water_resistant"}}
FIELD_TERMS = {
    "warranty_months": r"\bwarranty\b",
    "delivery_days": r"\b(?:delivery|ships?|shipping)\b",
    "availability": r"\b(?:in stock|out of stock|available now)\b",
    "supports_5g": r"\b5G\b",
    "supports_nfc": r"\bNFC\b",
    "wireless_charging": r"\bwireless charging\b",
    "dual_sim": r"\bdual[- ]SIM\b",
    "water_resistance": r"\b(?:water[- ]?(?:resistan\w+|proof)|IP\d\d)\b",
    "bluetooth": r"\bbluetooth\b(?! version)",
    "noise_cancelling": r"\bnoise[- ]cancell?ing\b",
    "dishwasher_safe": r"\bdishwasher[- ]safe\b",
    "dimmable": r"\bdimmable\b",
    "rechargeable": r"\brechargeable\b",
    "wifi": r"\bwi-?fi\b",
}


def _numbers(text: str) -> set[float]:
    return {float(n.replace(",", "")) for n in NUMBER.findall(text)}


def problems(
    claim: Claim,
    evidence: Sequence[Evidence],
    allowed_numbers: Collection[float] = (),
    all_titles: ProductNames | Collection[str] = (),
) -> list[str]:
    """Why this claim is not supported. An empty list means it is."""
    by_id = {item.id: item for item in evidence}
    cited = [by_id[i] for i in claim.evidence_ids if i in by_id]
    if not claim.evidence_ids or len(cited) != len(claim.evidence_ids):
        return ["missing or unknown citation"]
    if all(item.field == "guide" for item in cited):
        # A guide answer quotes the guide. Nothing else may be added to it.
        text = normalize_text(claim.text)
        return [] if any(text in normalize_text(i.value) for i in cited) else ["not in the guide"]

    found = []
    text = claim.text
    quoted = [item.value for item in cited if item.field == "description"]
    checked = text
    for value in quoted:
        checked = checked.replace(value.rstrip("."), " ")

    known = set(allowed_numbers)
    for item in cited:
        known |= _numbers(item.label) | _numbers(item.value) | _numbers(item.product_name or "")
    extra = _numbers(checked) - known
    if extra:
        found.append(f"number not in evidence: {sorted(extra)}")

    titles = {i.product_name for i in cited if i.product_name}
    cited_names = {normalize_text(n) for t in titles for n in (t, short_name(t))}
    named = ProductNames.of(all_titles).mentioned(normalize_text(checked))
    # "Aster Pro" inside "Aster Pro Max" is not a mention of a second phone.
    named = {n for n in named if not any(n != o and n in o for o in named)}
    if named - cited_names:
        found.append("names a product that is not cited")

    fields = {item.field for item in cited}
    without_names = checked
    for title in sorted(titles, key=len, reverse=True):
        for name in (title, short_name(title)):
            without_names = re.sub(re.escape(name), " ", without_names, flags=re.I)
    # A cited value may be repeated word for word: "20 hours" is fine where a listing says so.
    unquoted = without_names
    for item in sorted(cited, key=lambda i: -len(i.value)):
        if len(item.value) > 3:
            unquoted = re.sub(re.escape(item.value), " ", unquoted, flags=re.I)
    if UNSUPPORTED.search(unquoted):
        found.append("claims something the catalogue cannot show")

    for name, pattern in FIELD_TERMS.items():
        if not re.search(pattern, without_names, re.I):
            continue
        names = SAME_FEATURE.get(name, {name})
        facts = [item for item in cited if item.field in names]
        if not names & fields:
            found.append(f"{BY_KEY[name].label} is not cited")
        elif BY_KEY[name].kind == "bool" and len(facts) == 1:
            shown = facts[0].value
            stated = re.search(rf"{re.escape(facts[0].label)}:? (Yes|No)\b", without_names)
            if stated:
                wrong = stated.group(1) != shown
            else:
                denies = bool(NEGATION.search(without_names))
                wrong = denies == (shown == "Yes")
            if wrong:
                found.append(f"contradicts {facts[0].label}: {shown}")
    return found


def supported(
    claims: Sequence[Claim],
    evidence: Sequence[Evidence],
    allowed_numbers: Collection[float] = (),
    all_titles: ProductNames | Collection[str] = (),
) -> tuple[list[Claim], list[tuple[Claim, list[str]]]]:
    kept, dropped = [], []
    for claim in claims:
        why = problems(claim, evidence, allowed_numbers, all_titles)
        if why:
            dropped.append((claim, why))
        else:
            kept.append(claim)
    return kept, dropped
