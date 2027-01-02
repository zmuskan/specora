"""Read category-specific facts out of an Amazon Berkeley Objects listing.

Each value comes from a structured source field or from words in the English title or bullets, and
the words are kept beside it. Nothing is guessed: if the listing does not say it, there is no
value. "No" is only recorded when the listing itself says no.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

Found = tuple[Any, str]  # the value, and the source words that support it
NUMBER = r"(\d+(?:[.,]\d+)?)"
CM_PER_INCH = 2.54
KG_PER_POUND = 0.45359237


@dataclass
class Listing:
    """The English text of one record, title first, plus its structured fields."""

    title: str
    lines: list[str]
    fields: dict[str, str] = field(default_factory=dict)

    @property
    def texts(self) -> list[str]:
        return [self.title, *self.lines]


def _quote(text: str, start: int, end: int, margin: int = 50) -> str:
    left = max(0, start - margin)
    right = min(len(text), end + margin)
    if left:
        left = text.find(" ", left, start) + 1 or left
    if right < len(text):
        space = text.rfind(" ", end, right)
        right = space if space > 0 else right
    return ("…" if left else "") + text[left:right].strip() + ("…" if right < len(text) else "")


def _first(listing: Listing, *patterns: str) -> tuple[re.Match[str], str] | None:
    for pattern in patterns:
        rule = re.compile(pattern, re.I)
        for text in listing.texts:
            if match := rule.search(text):
                return match, _quote(text, *match.span())
    return None


def _num(raw: str) -> float:
    # "1,200" is a thousand separator; "1,5" is a decimal comma.
    raw = (
        raw.replace(",", "") if re.fullmatch(r"\d{1,3}(?:,\d{3})+", raw) else raw.replace(",", ".")
    )
    value = round(float(raw), 2)
    return int(value) if value.is_integer() else value


def _number(
    listing: Listing, *patterns: str, low: float, high: float, scale: float = 1
) -> Found | None:
    hit = _first(listing, *patterns)
    if not hit:
        return None
    value = round(_num(hit[0].group(1)) * scale, 2)
    return (
        (int(value) if float(value).is_integer() else value, hit[1])
        if low <= value <= high
        else None
    )


def _flag(listing: Listing, yes: str, no: str | None = None) -> Found | None:
    if no and (hit := _first(listing, no)):
        return False, hit[1]
    if hit := _first(listing, yes):
        return True, hit[1]
    return None


def wireless(item: Listing) -> Found | None:
    named = re.search(r"\b(?:bluetooth|wireless|wired)\b", item.title, re.I)
    if named:
        return named.group().lower() != "wired", item.title
    return _flag(
        item,
        r"\bwireless(?:ly)?\b(?! charg)|\bbluetooth\b",
        r"connectivity technology: wired|\bwired (?:headphones?|headset|earphones?|keyboard|mouse|connection)\b|3\.5 ?-?mm (?:gold[- ]plated )?(?:plug|jack|audio jack|connector)",
    )


def bluetooth(item: Listing) -> Found | None:
    return _flag(item, r"\bbluetooth\b", r"\b(?:no|not|without) bluetooth\b|not bluetooth")


def battery_hours(item: Listing) -> Found | None:
    hit = _first(
        item,
        r"(?:up to |run(?:s|ning)? (?:for |up to )*|lasts? (?:for |up to )*|battery (?:life|time)[^.|]{0,25}?)"
        + NUMBER
        + r"\+?[ -]?(?:hours?|hrs?)\b",
        NUMBER
        + r"\+?[ -]?(?:hours?|hrs?)\b[^.|]{0,20}\b(?:play(?:back|time)?|music|battery|talk|listening)",
    )
    if not hit or re.search(r"bulb|lifetime|lamp", hit[1], re.I):
        return None
    hours = _num(hit[0].group(1))
    return (hours, hit[1]) if 1 <= hours <= 200 else None


def fit(item: Listing) -> Found | None:
    hit = _first(item, r"\b(over|on|in)[- ]ear\b", r"\b(ear)buds?\b")
    if not hit:
        return None
    word = hit[0].group(1).lower()
    return {"over": "Over-ear", "on": "On-ear"}.get(word, "In-ear"), hit[1]


def water_resistant(item: Listing) -> Found | None:
    return _flag(
        item,
        r"\b(?:water|splash|weather)[- ]?(?:resistant|proof|repellent|resistance)\b|\bIPX?\d{1,2}\b",
        r"\bnot (?:water|weather)[- ]?(?:resistant|proof)\b",
    )


def power_w(item: Listing) -> Found | None:
    # "60W equivalent" is how bright a bulb looks, not what it uses.
    return _number(
        item,
        r"(?<!used with an )"
        + NUMBER
        + r"[ -]?(?:watts?|w)\b(?![ -]*(?:equivalent|eq\b|incandescent|x\b|['\"”]))",
        low=0.5,
        high=5000,
    )


def capacity_l(item: Listing) -> Found | None:
    for pattern, scale in (
        (NUMBER + r"[ -]?(?:litres?|liters?|ltrs?|l)\b(?! ?x)", 1),
        (NUMBER + r"[ -]?(?:ml|millilit(?:re|er)s?)\b", 0.001),
        (NUMBER + r"[ -]?(?:quarts?|qts?)\b", 0.946353),
        (NUMBER + r"[ -]?gallons?\b", 3.785412),
        (NUMBER + r"[ -]?(?:fl\.? ?oz|fluid ounces?)\b", 0.0295735),
    ):
        if found := _number(item, pattern, low=0.02, high=700, scale=scale):
            return found
    return None


def resolution(item: Listing) -> Found | None:
    hit = _first(item, r"\b(8k|4k|ultra hd|uhd|2160p|1440p|1080p|full hd|720p)\b")
    if not hit:
        return None
    word = hit[0].group(1).lower()
    name = {"ultra hd": "4K", "uhd": "4K", "2160p": "4K", "full hd": "1080p"}.get(word)
    return name or (word.upper() if word.endswith("k") else word), hit[1]


def screen_size_in(item: Listing) -> Found | None:
    hit = _first(
        item,
        r"(?:tvs?|televisions?|screens?|monitors?)\b[^.|]{0,25}?\d{2}(?:\.\d)?[\s\"”-]*(?:inch(?:es)?|in)?\s*(?:to|-|–)\s*"
        r"(\d{2,3})\b",
        r"\d{2}(?:\.\d)?[\s\"”-]*(?:inch(?:es)?)?\s*(?:to|-|–)\s*(\d{2,3})[\s\"”-]*(?:inch(?:es)?)?\s*(?:tvs?|screens?|monitors?|flat)",
        r"\b(\d{2,3}(?:\.\d)?)[\s-]*(?:\"|”|inch(?:es)?|-inch)[^.|]{0,25}?\b(?:tvs?|screen|monitor|laptops?|display|macbook)",
        r"\b(?:laptops?|macbook)[^.|]{0,40}?(\d{2}(?:\.\d)?)[\s-]*(?:\"|”|inch)",
    )
    if not hit:
        return None
    inches = _num(hit[0].group(1))
    return (inches, hit[1]) if 7 <= inches <= 150 else None


def cable_length_m(item: Listing) -> Found | None:
    if not re.search(
        r"\b(?:cables?|cords?|leads?)\b(?! (?:ties?|clips?|sleeves?|covers?|manage))",
        item.title,
        re.I,
    ):
        return None
    for pattern, scale in (
        (NUMBER + r"[ -]?(?:met(?:er|re)s?|m)\b(?! ?a)", 1),
        (NUMBER + r"[ -]?(?:cm|centimet(?:er|re)s?)\b", 0.01),
        (NUMBER + r"[ -]?(?:feet|foot|ft|['’])(?![a-z])", 0.3048),
        (NUMBER + r"[ -]?(?:inch(?:es)?|[\"”])", 0.0254),
    ):
        rule = re.compile(pattern, re.I)
        if match := rule.search(item.title):
            value = round(_num(match.group(1)) * scale, 2)
            if 0.05 <= value <= 60:
                return value, item.title
    return None


def voice_assistant(item: Listing) -> Found | None:
    hit = _first(
        item,
        r"\b(?:works? with|compatible with|control(?:led)? (?:by|with|via)|supports?)[^.|]{0,40}?\b(alexa|google (?:home|assistant)|homekit)\b",
    )
    return (hit[0].group(1).title().replace("Homekit", "HomeKit"), hit[1]) if hit else None


def colour_temperature_k(item: Listing) -> Found | None:
    return _number(item, r"\b(\d{4}) ?k(?:elvin)?\b", low=1800, high=7000)


def bulb_included(item: Listing) -> Found | None:
    return _flag(
        item,
        r"\bbulbs? (?:is |are )?included\b|\bwith (?:led )?(?:light )?bulbs?\b|\bincludes? [^.|]{0,20}\bbulbs?\b",
        r"\bbulbs? (?:is |are )?(?:not included|sold separately)\b|\b(?:without|no) bulbs?\b",
    )


BED_SIZES = (
    ("California King", r"\bcal(?:ifornia)?[ -]king\b"),
    ("Super King", r"\bsuper[ -]king\b"),
    ("Twin XL", r"\btwin(?:[ -]xl|[ -]extra[ -]long)\b"),
    ("King", r"\bking\b"),
    ("Queen", r"\bqueen\b"),
    ("Full", r"\bfull(?:/double|[ -]size)?\b(?=[^|]{0,40}$|,|/)"),
    ("Double", r"\bdouble\b(?! (?:sided|brushed|stitch|row|door|pack|hem))"),
    ("Twin", r"\btwin\b(?! pack)"),
    ("Single", r"\bsingle\b(?![ -](?:ply|sided|piece|unit))"),
)


def bed_size(item: Listing) -> Found | None:
    for name, pattern in BED_SIZES:
        if re.search(pattern, item.title, re.I):
            return name, item.title
    return None


def dimmable(item: Listing) -> Found | None:
    return _flag(item, r"\bdimm(?:able|er|ing)\b", r"\b(?:non|not)[- ]?dimm?able\b")


def dishwasher_safe(item: Listing) -> Found | None:
    return _flag(
        item,
        r"\bdishwasher[- ]safe\b|\bsafe for (?:the )?dishwasher\b",
        r"\bnot dishwasher[- ]safe\b|\bhand[- ]wash only\b",
    )


def induction(item: Listing) -> Found | None:
    return _flag(
        item,
        r"\binduction[^.|]{0,20}(?:compatible|friendly|base|bottom|ready)|(?:compatible|suitable|works?)[^.|]{0,60}\binduction\b",
        r"\b(?:except|excluding|not|without)[^.|;]{0,45}\binduction\b|non[- ]induction",
    )


def rechargeable(item: Listing) -> Found | None:
    return _flag(item, r"\bre-?chargeable\b", r"\bno[nt][- ]?rechargeable\b")


def max_load_kg(item: Listing) -> Found | None:
    near = r"(?:up to|maximum(?: load| weight)?(?: capacity)?(?: of)?|max\.?(?: load)?|holds?|supports?|capacity(?: of)?)[^.|]{0,20}?"
    return _number(item, near + NUMBER + r" ?(?:kg|kilograms?)\b", low=0.2, high=3000) or _number(
        item, near + NUMBER + r"[ -]?(?:lbs?|pounds?)\b", low=0.2, high=3000, scale=KG_PER_POUND
    )


def pack_count(item: Listing) -> Found | None:
    rule = r"\b(?:pack of |set of )(\d{1,4})\b|\b(\d{1,4})[ -]?(?:packs?|count|ct)\b"
    if match := re.search(rule, item.title, re.I):
        return int(match.group(1) or match.group(2)), item.title
    return None


def piece_count(item: Listing) -> Found | None:
    rule = r"\b(\d{1,3})[ -]?(?:pieces?|pcs?)\b|\bset of (\d{1,3})\b"
    if match := re.search(rule, item.title, re.I):
        return int(match.group(1) or match.group(2)), item.title
    return None


def paper_size(item: Listing) -> Found | None:
    hit = _first(item, r"\b(A[345]|letter|legal)[- ](?:size|paper|sized)\b", r"\b(A[345])\b")
    return (hit[0].group(1).capitalize(), hit[1]) if hit else None


def case_type(item: Listing) -> Found | None:
    title = item.title.lower()
    for name, words in (
        ("Screen protector", ("screen protector", "tempered glass", "screen guard")),
        ("Flip case", ("flip cover", "flip case", "wallet case", "folio")),
        ("Hard case", ("hard case", "hard back", "polycarbonate", "pc case")),
        ("Soft case", ("silicone", "tpu", "soft case", "gel case")),
    ):
        if any(word in title for word in words):
            return name, item.title
    return None


# A stand, case or cable for a speaker does not itself have Bluetooth or a battery.
ADD_ON = re.compile(
    r"\b(?:stands?|clips?|cables?|covers?|straps?|strings?|cases?|capo|hangers?|mounts?)\b", re.I
)
ELECTRONIC = {
    "wireless", "bluetooth", "bluetooth_version", "noise_cancelling", "battery_hours",
    "microphone", "power_w",
}  # fmt: skip


def is_add_on(title: str) -> bool:
    head = re.split(r"\b(?:for|with|and|compatible)\b|[+&]", title, maxsplit=1, flags=re.I)[0]
    return bool(ADD_ON.search(head))


EXTRACTORS: dict[str, Callable[[Listing], Found | None]] = {
    "wireless": wireless,
    "bluetooth": bluetooth,
    "bluetooth_version": lambda i: _number(
        i, r"\bbluetooth(?: version| v\.?)?[ -]?v?([2-6]\.\d)\b", low=2, high=6.9
    ),
    "noise_cancelling": lambda i: _flag(
        i,
        r"^(?!.*\bmic)(?=.*?\b(?:noise[- ]cancell?(?:ing|ation)|ANC)\b)",
        r"\b(?:not|no|without) (?:active )?noise[- ]cancell",
    ),
    "battery_hours": battery_hours,
    "microphone": lambda i: _flag(
        i, r"\b(?:microphone|built-in mic|with mic|mic)\b", r"\b(?:no|without) mic(?:rophone)?\b"
    ),
    "fit": fit,
    "water_resistant": water_resistant,
    "power_w": power_w,
    "capacity_l": capacity_l,
    "usb_c": lambda i: _flag(i, r"\busb[- ]?(?:type[- ]?)?c\b|\btype[- ]c\b"),
    "resolution": resolution,
    "screen_size_in": screen_size_in,
    "cable_length_m": cable_length_m,
    "battery_capacity_mah": lambda i: _number(i, NUMBER + r" ?mah\b", low=50, high=60000),
    "rechargeable": rechargeable,
    "wifi": lambda i: _flag(i, r"\bwi-?fi\b"),
    "voice_assistant": voice_assistant,
    "lumens": lambda i: _number(i, NUMBER + r"[ -]?(?:lumens?|lm)\b", low=5, high=60000),
    "colour_temperature_k": colour_temperature_k,
    "dimmable": dimmable,
    "bulb_included": bulb_included,
    "bed_size": bed_size,
    "thread_count": lambda i: _number(
        i,
        r"\b(\d{3,4})[- ]?(?:thread[- ]?count|tc)\b",
        r"thread count (?:of )?(\d{3,4})\b",
        low=80,
        high=2000,
    ),
    "dishwasher_safe": dishwasher_safe,
    "induction": induction,
    "max_load_kg": max_load_kg,
    "pack_count": pack_count,
    "piece_count": piece_count,
    "paper_size": paper_size,
    "case_type": case_type,
}

_UNIT = r"\s*(\"|”|''|inch(?:es)?|in\.?|cm|centimet(?:er|re)s?|mm)?\s*-?\s*"
_AXIS = {"w": "width_cm", "d": "depth_cm", "h": "height_cm", "l": "depth_cm"}


def stated_size(item: Listing) -> dict[str, Found]:
    """Width, depth and height, only where the text labels each one ("32"W x 28"D x 35"H").

    The structured item_dimensions are not used for this. Checked against listings that state
    their size, they often name the axes differently or describe the box.
    """
    labelled = re.compile(
        NUMBER + _UNIT + r"(?:\(?)([WDHL])(?:idth|epth|eight|ength)?\b(?!\s*[x×*/]\s*[WDHL]\b)\)?",
        re.I,
    )
    best: dict[str, Found] = {}
    for text in item.texts:
        found: dict[str, Found] = {}
        matches = list(labelled.finditer(text))
        letters = [m.group(3).lower() for m in matches]
        if ordered := _ordered_size(text, fronted=bool(FRONTED.search(item.title))):
            # "140 x 110 x 76 cm (W x D x H)" names every side, so it is the overall size.
            if len(ordered) > len(best):
                best = ordered
            continue
        unit = next((m.group(2) for m in matches if m.group(2)), "")
        # A bare "5 W" is watts and "10 L" is litres, so a unit of length has to be present.
        if not unit:
            continue
        for match in matches:
            letter = match.group(3).lower()
            if letter == "l" and ("d" in letters or "w" not in letters):
                continue  # length means depth only beside a width, as with rugs
            key = _AXIS[letter]
            if key in found:
                continue
            word = (match.group(2) or unit).lower()
            scale = 1 if word.startswith(("cm", "cent")) else 0.1 if word == "mm" else CM_PER_INCH
            value = round(_num(match.group(1)) * scale, 1)
            if 0.5 <= value <= 1500:
                found[key] = (value, _quote(text, *match.span(), margin=30))
        # The line that labels the most sides is the overall size. A title's own width still wins.
        if len(found) > len(best):
            best = {**found, **best} if text is not item.title and best else found
    if not best and (match := RUG_SIZE.search(item.title)):
        feet = [int(match.group(i)) + int(match.group(i + 1) or 0) / 12 for i in (1, 3)]
        short, long = sorted(round(f * 30.48, 1) for f in feet)
        best = {"width_cm": (short, item.title), "depth_cm": (long, item.title)}
    return best


_BY = r"\s*[x×*]\s*"
_SIDES = rf"([WDHL])(?:idth|epth|eight|ength)?{_BY}([WDHL])(?:idth|epth|eight|ength)?(?:{_BY}([WDHL])(?:idth|epth|eight|ength)?)?\b"
_SIZES = (
    rf"{NUMBER}{_BY}{NUMBER}(?:{_BY}{NUMBER})?\s*(cms?|centimet(?:er|re)s?|mm|inch(?:es)?|in\b|\")"
)
SIZE_THEN_SIDES = re.compile(rf"{_SIZES}\.?\s*[(\[]?\s*{_SIDES}", re.I)
SIDES_THEN_SIZE = re.compile(rf"{_SIDES}\s*[)\]]?\s*[:=]?\s*{_SIZES}", re.I)


# Furniture that stands with its longer side to the room, so its "length" is what a shopper calls width.
FRONTED = re.compile(
    r"\b(?:desks?|tables?|cabinets?|sofas?|bookcases?|shel(?:f|ves)|consoles?|dressers?|sideboards?"
    r"|tv (?:stands?|units?)|bench(?:es)?)\b",
    re.I,
)


def _ordered_size(text: str, fronted: bool = False) -> dict[str, Found]:
    """Sizes written as one list with the sides named in the same order."""
    if match := SIZE_THEN_SIDES.search(text):
        numbers, unit, sides = match.groups()[:3], match.group(4), match.groups()[4:7]
    elif match := SIDES_THEN_SIZE.search(text):
        sides, numbers, unit = match.groups()[:3], match.groups()[3:6], match.group(7)
    else:
        return {}
    pairs = [(n, s.lower()) for n, s in zip(numbers, sides, strict=True) if n and s]
    letters = [s for _, s in pairs]
    if len(pairs) != sum(n is not None for n in numbers) or len(set(letters)) != len(letters):
        return {}  # a side is missing or named twice, so the order is not certain
    word = unit.lower()
    scale = 1 if word.startswith(("cm", "cent")) else 0.1 if word == "mm" else CM_PER_INCH
    found: dict[str, Found] = {}
    if fronted and {"l", "w"} <= set(letters) and "d" not in letters:
        pairs = [(n, {"l": "w", "w": "d"}.get(s, s)) for n, s in pairs]
        letters = [s for _, s in pairs]
    for number, letter in pairs:
        if letter == "l":
            # Length beside a width is the depth. Beside a depth it is the longer, front side.
            letter = "d" if "w" in letters else "w"
        value = round(_num(number) * scale, 1)
        if 0.5 <= value <= 1500 and _AXIS[letter] not in found:
            found[_AXIS[letter]] = (value, _quote(text, *match.span(), margin=10))
    return found


# 5' x 8' or 2'6" x 8', as rug titles write it.
_FEET = r"(\d{1,2})\s*['’]\s*(?:(\d{1,2})\s*[\"”]?)?"
RUG_SIZE = re.compile(_FEET + r"\s*[x×]\s*" + _FEET, re.I)


COLOURS = (
    ("Multicolour", r"multi"),
    ("Grey", r"gr[ae]y|charcoal|graphite|slate|ash|smoke"),
    ("Black", r"black|ebony|onyx"),
    ("White", r"white"),
    ("Silver", r"silver|chrome|nickel|stainless"),
    ("Gold", r"gold|brass"),
    ("Bronze", r"bronze|copper"),
    ("Navy", r"navy"),
    ("Teal", r"teal|turquoise|aqua"),
    ("Blue", r"blue|indigo|denim"),
    ("Green", r"green|olive|sage|emerald"),
    ("Red", r"red|burgundy|maroon|crimson"),
    ("Pink", r"pink|blush|rose"),
    ("Purple", r"purple|plum|lavender|violet"),
    ("Orange", r"orange|rust|terracotta|coral"),
    ("Yellow", r"yellow|mustard"),
    ("Beige", r"beige|cream|ivory|oat(?:meal)?|linen|sand|taupe|natural|tan|camel"),
    ("Brown", r"brown|walnut|espresso|oak|chestnut|cognac|java|chocolate|mahogany|teak|wood"),
    ("Clear", r"clear|transparent"),
)
MATERIALS = (
    ("Stainless steel", r"stainless"),
    ("Cast iron", r"cast iron"),
    ("Leather", r"(?<!faux )(?<!pu )(?<!synthetic )leather(?!ette)"),
    ("Faux leather", r"faux leather|pu leather|synthetic leather|leatherette|polyurethane leather"),
    ("Velvet", r"velvet"),
    ("Cotton", r"cotton"),
    ("Linen", r"linen"),
    ("Wool", r"wool"),
    ("Microfibre", r"micro ?fib(?:er|re)"),
    ("Polyester", r"polyester"),
    ("Bamboo", r"bamboo"),
    ("Engineered wood", r"engineered wood|mdf|particle ?board|plywood"),
    ("Wood", r"wood|oak|walnut|pine|sheesham|acacia|hardwood"),
    ("Glass", r"glass"),
    ("Ceramic", r"ceramic|porcelain|stoneware|earthenware"),
    ("Marble", r"marble"),
    ("Silicone", r"silicone?"),
    ("Aluminium", r"alumini?um"),
    ("Steel", r"steel"),
    ("Brass", r"brass"),
    ("Zinc", r"zinc"),
    ("Iron", r"\biron"),
    ("Metal", r"metal|alloy"),
    ("TPU", r"tpu|thermoplastic"),
    ("Polycarbonate", r"polycarbonate"),
    ("Foam", r"foam"),
    ("Nylon", r"nylon"),
    ("Rubber", r"rubber|neoprene"),
    ("Paper", r"paper|cardboard"),
    ("Canvas", r"canvas"),
    ("Plastic", r"plastic|polypropylene|pvc|acrylic|melamine|vinyl|abs"),
    ("Fabric", r"fabric|textile"),
)


def _named(text: str, names: tuple[tuple[str, str], ...]) -> str | None:
    """The family named first in the text, so "Black/Grey" is black."""
    hits = [
        (m.start(), order, name)
        for order, (name, pattern) in enumerate(names)
        if (m := re.search(rf"(?<![a-z])(?:{pattern})(?![a-z])", text, re.I))
    ]
    if not hits:
        return None
    first = min(hits)[0]
    return next(name for start, _, name in sorted(hits, key=lambda h: h[1]) if start == first)


# Words in a title that name a material or a style as often as a colour.
NOT_A_COLOUR = re.compile(
    r"\b(?:wood\w*|walnut|oak|teak|mahogany|stainless|chrome|nickel|brass|copper|bronze|gold|silver|"
    r"linen|denim|natural|clear|rose|ash|slate|sand|rust\w*|multi\w*|java|sage)\b",
    re.I,
)


def _disagrees(colour: str, title: str) -> bool:
    """The title names colours, and the recorded one is not among them."""
    title = NOT_A_COLOUR.sub(" ", title)
    named = {
        name
        for name, pattern in COLOURS
        if re.search(rf"(?<![a-z])(?:{pattern})(?![a-z])", title, re.I)
    }
    return bool(named) and colour not in named | {"Multicolour", "Clear"}


def extract(item: Listing, wanted: tuple[str, ...]) -> tuple[dict[str, Any], dict[str, str]]:
    """Values for the attributes this category uses, and the source words behind each one."""
    values: dict[str, Any] = {}
    sources: dict[str, str] = {}

    def put(key: str, found: Found | None) -> None:
        if found is not None and key not in values:
            values[key], sources[key] = found

    add_on = is_add_on(item.title)
    for key in wanted:
        if key in EXTRACTORS and not (add_on and key in ELECTRONIC and "pack_count" not in wanted):
            put(key, EXTRACTORS[key](item))
    if {"width_cm", "depth_cm", "height_cm"} & set(wanted):
        for key, found in stated_size(item).items():
            put(key, found)
    for key, names, field_name in (
        ("colour", COLOURS, "color"),
        ("material", MATERIALS, "material"),
    ):
        if key in wanted:
            listed = item.fields.get(field_name, "")
            name = _named(listed, names)
            if name and key == "colour" and _disagrees(name, item.title):
                continue  # The record contradicts its own title, so neither is taken.
            if name:
                put(key, (name, f"{field_name}: {listed}"))
            elif name := _named(item.title, names):
                put(key, (name, item.title))
    if "finish" in wanted and (finish := item.fields.get("finish_type")):
        put("finish", (finish[:60], f"finish_type: {finish}"))
    if "weight_kg" in wanted and (pounds := item.fields.get("item_weight_lb")):
        kilograms = round(float(pounds) * KG_PER_POUND, 3)
        if 0.005 <= kilograms <= 500:
            put("weight_kg", (kilograms, f"item_weight: {pounds} pounds"))
    return values, {k: v[:240] for k, v in sources.items()}
