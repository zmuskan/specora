"""Read requests for any kind of product: what it is, and which of its features are must-haves.

Used when the catalogue holds more than phones. As in rules.py, each rule removes the words it
used. A feature only becomes a requirement where that category has it; otherwise the word stays in
the search text, so "gaming mouse" looks for gaming and "red nose" does not ask for a colour twice.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from typing import Protocol

from app.services.catalogue.fields import format_number
from app.services.catalogue.kinds import BY_KIND, KINDS
from app.services.catalogue.taxonomy import BY_CATEGORY, CATEGORIES

NUMBER = r"(\d[\d,]*(?:\.\d+)?)"
UPPER = (
    r"(?:under|below|less than|lower than|max(?:imum)?(?: of)?|within|up ?to|at most|no more than|"
    r"not more than|no (?:wider|taller|deeper|longer|heavier) than|"
    r"(?:narrower|shorter|lighter|smaller) than|<=?)"
)
LOWER = (
    r"(?:at least|min(?:imum)?(?: of)?|above|over|more than|greater than|"
    r"(?:wider|taller|deeper|longer|bigger|larger) than|>=?)"
)
NEGATIVE = r"(?:without|no|not|non|exclude|excluding|minus|lacking|does ?n[o']?t have)"
REMOVE = r"(?:remove|forget|clear|drop|ignore|cancel|delete|lose|without any|no longer (?:need|want|care about)|any)"

FLAGS = {
    "noise_cancelling": r"anc|(?:active )?noise[- ]?cancel?l(?:ing|ation|ed)|noise[- ]cancelation",
    "bluetooth": r"bluetooth|bt(?= (?:speaker|headphone|mouse|keyboard))",
    "water_resistant": r"water[ -]?(?:proof|resistant|resistance)|splash[ -]?proof|weather[ -]?(?:proof|resistant)",
    "usb_c": r"usb[ -]?c|type[ -]c|usb type[ -]c",
    "rechargeable": r"re-?chargeable",
    "wifi": r"wi-?fi",
    "dimmable": r"dimmable|dimmer",
    "bulb_included": r"(?:with (?:a )?)?bulbs? included|with (?:a )?bulbs?|includes? bulbs?",
    "dishwasher_safe": r"dish ?washer[ -](?:safe|proof)",
    "induction": r"induction[ -](?:compatible|safe|friendly|base|ready|bottom)|(?:works|work|use|for|on) (?:on |with )?induction(?: hobs?| cooktops?| stoves?)?",
    "microphone": r"(?:with (?:a )?(?:built-?in )?|has (?:a )?)(?:mic|microphone)|built-?in (?:mic|microphone)",
    "wireless": r"wireless|cordless|wire[ -]?free",
}
WIRED = r"wired|corded"

COLOURS = {
    "Black": r"black",
    "White": r"white",
    "Grey": r"gr[ae]y|charcoal|slate",
    "Brown": r"brown|tan|chocolate|espresso(?! m)",
    "Beige": r"beige|cream|ivory|taupe",
    "Blue|Navy": r"blue",
    "Navy": r"navy(?: blue)?",
    "Silver": r"silver",
    "Green": r"green|olive",
    "Red": r"red|burgundy|maroon",
    "Clear": r"transparent|clear(?= (?:case|cover|phone|glass|bulb|back))",
    "Gold": r"gold(?:en)?",
    "Pink": r"pink|blush",
    "Bronze": r"bronze",
    "Teal": r"teal|turquoise|aqua",
    "Yellow": r"yellow|mustard",
    "Purple": r"purple|lavender|violet",
    "Orange": r"orange",
    "Multicolour": r"multi-?colou?r(?:ed)?|colou?rful",
}
MATERIALS = {
    "Cast iron": r"cast[ -]iron",
    "Engineered wood": r"engineered wood|mdf|plywood|particle ?board",
    "Faux leather": r"(?:faux|vegan|pu|synthetic|fake) leather|leatherette",
    "Leather": r"(?:real |genuine )?leather",
    "Stainless steel": r"stainless(?:[ -]steel)?",
    "Steel|Stainless steel": r"steel",
    "Metal|Steel|Stainless steel|Aluminium|Iron|Cast iron|Brass": r"metal(?:lic)?",
    "Wood|Engineered wood": r"wood(?:en)?|solid wood",
    "Plastic": r"plastic",
    "Cotton": r"cotton",
    "Polyester": r"polyester",
    "Glass": r"glass",
    "Ceramic": r"ceramic|porcelain|stoneware",
    "Silicone": r"silicone?",
    "Wool": r"wool(?:len)?",
    "Aluminium": r"alumin(?:i)?um",
    "Velvet": r"velvet",
    "Brass": r"brass",
    "Microfibre": r"micro-?fib(?:re|er)",
    "Linen": r"linen",
    "Foam": r"(?:memory )?foam",
    "Rubber": r"rubber",
    "Marble": r"marble",
    "Bamboo": r"bamboo",
    "Nylon": r"nylon",
    "Fabric": r"fabric|upholstered",
}
BED_SIZES = {
    "California King": r"cal(?:ifornia)? king",
    "Super King": r"super king",
    "Twin XL": r"twin xl",
    "Queen": r"queen",
    "King": r"king",
    "Twin": r"twin",
    "Double": r"double",
    "Full": r"full",
    "Single": r"single",
}
RESOLUTIONS = {"4K": r"4k(?: uhd)?|uhd|ultra hd", "1080p": r"1080p?|full hd|fhd", "720p": r"720p?"}
FITS = {
    "In-ear": r"in[ -]ears?",
    "Over-ear": r"over[ -](?:the[ -])?ears?",
    "On-ear": r"on[ -]ears?",
}
CASE_TYPES = {
    "Hard case": r"hard(?= (?:back|case|cover|;))",
    "Soft case": r"soft(?= (?:back|case|cover|;))",
    "Flip case": r"flip|wallet(?= case)",
}
CHOICES = {
    "colour": COLOURS,
    "material": MATERIALS,
    "bed_size": BED_SIZES,
    "resolution": RESOLUTIONS,
    "fit": FITS,
    "case_type": CASE_TYPES,
    "paper_size": {"A4": r"a4", "A5": r"a5", "Letter": r"letter(?:[- ]size)?", "Legal": r"legal"},
    "condition": {"Renewed": r"renewed|refurbished"},
}
# These only mean a size or a type next to the right product, never in a general request.
NEEDS_SHELF = {"bed_size", "case_type", "paper_size", "resolution", "fit"}

# What people call each fact when they ask about it or drop it.
FIELD_WORDS = {
    "colour": r"colou?rs?",
    "material": r"materials?|made (?:of|from)|fabric",
    "width_cm": r"width|how wide|wide|narrow(?:er|est)?|size|dimensions?|how big|measurements?",
    "depth_cm": r"depth|how deep|how long|length|size|dimensions?|how big|measurements?",
    "height_cm": r"height|how tall|how high|tall(?:er|est)?|size|dimensions?|how big|measurements?",
    "weight_kg": r"weights?|heavy|heavier|heaviest|light(?:er|est)|weigh",
    "capacity_l": r"capacity|how much (?:does it|do they|can it) hold|lit(?:er|re)s?|volume",
    "power_w": r"power|watt(?:s|age)?",
    "battery_hours": r"battery(?: life| time)?|playtime|play time|how long does (?:it|the battery) last",
    "battery_capacity_mah": r"battery(?: capacity| size)?|mah",
    "bluetooth": r"bluetooth",
    "bluetooth_version": r"bluetooth version",
    "noise_cancelling": r"anc|noise[- ]?cancel?l\w+",
    "wireless": r"wireless|cordless|wired",
    "microphone": r"mic|microphone",
    "water_resistant": r"water[ -]?(?:proof|resistant|resistance)",
    "usb_c": r"usb[ -]?c|type[ -]c",
    "resolution": r"resolution|4k",
    "screen_size_in": r"screen size|tv size",
    "cable_length_m": r"cable length|how long|length",
    "rechargeable": r"re-?chargeable",
    "wifi": r"wi-?fi",
    "lumens": r"brightness|lumens?|how bright|bright(?:er|est)?",
    "colour_temperature_k": r"colou?r temperature|kelvin|warm white|cool white",
    "dimmable": r"dimmable",
    "bulb_included": r"bulbs?",
    "bed_size": r"bed size|mattress size",
    "thread_count": r"thread count",
    "dishwasher_safe": r"dish ?washer[ -]safe|dishwasher",
    "induction": r"induction",
    "max_load_kg": r"max(?:imum)? load|(?:weight|load) (?:limit|capacity)|how much weight",
    "compatible_with": r"compatib\w+|fits?|which phones?",
    "piece_count": r"pieces?|how many pieces",
    "pack_count": r"pack size|how many(?: in the pack)?",
    "model_number": r"model number",
}

SMALL = (
    r"(?:for )?(?:a |an |my |our )?(?:small|tiny|compact|little)(?:er)? (?:kitchens?|rooms?|flats?|apartments?|"
    r"spaces?|offices?|homes?|houses?|bathrooms?|bedrooms?|desks?(?= space)|counter(?:top)?s?|balcon(?:y|ies))"
    r"|compact|space[ -]saving|small(?:er|est)?(?! (?:dogs?|cats?|pets?|child|children|kids?|breeds?|animals?|business))"
    r"|takes? up (?:less|little) (?:space|room)"
)
BATTERY = (
    r"(?:good|great|best|better|long(?:er|est)?|decent|strong|big(?:ger|gest)?)(?: the)? "
    r"batter(?:y|ies)(?: life| backup)?|battery life|long[- ]lasting(?: battery)?|"
    r"priorit\w+ (?:the )?battery(?: life)?"
)
LIGHT = r"light[- ]?weight|lighter(?! than)|not (?:too )?heavy|easy to carry|portable"


class Message(Protocol):
    text: str

    def take(self, pattern: str) -> re.Match[str] | None: ...


@dataclass
class Wanted:
    """What the message says about the kind of product and its features."""

    kinds: list[str] = field(default_factory=list)
    kind_words: str = ""
    categories: list[str] = field(default_factory=list)
    attributes: dict[str, str] = field(default_factory=dict)
    cleared: list[str] = field(default_factory=list)
    preferences: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


# Words that end the part of a request which names the product itself.
BREAK = re.compile(
    r"[;,.!?]|\b(?:for|with|without|in|on|under|below|above|over|that|which|from|by|to|having|has|less|more|at)\b"
)
JOIN = re.compile(r"\b(?:and|or)\b|[/&]")


# Names shoppers use that would misfile products if the importer used them on titles.
ALSO_CALLED = {
    "frying-pan": r"pans?",
    "cookware-set": r"pots and pans",
    "trash-can": r"(?:kitchen |bathroom )?bins?",
    "headphones": r"airpods|buds|cans",
    "microwave": r"microwave ovens?|convection microwaves?",
    "mixer": r"juicer mixer grinders?|mixer grinders?",
    "console-table": r"tv stands?",
    "coffee-maker": r"(?:filter |drip )?coffee (?:brewers?|pots?)|percolators?|moka pots?",
    "faucet": r"taps?",
    "sofa": r"settees?|love ?seats?",
    "vacuum": r"hoovers?",
    "mattress-protector": r"mattress covers?",
}

ACCESSORY = re.compile(
    r"\s+(?:stands?|bags?|holders?|racks?|boxe?s?|filters?|pens?|cases?|covers?|sleeves?|parts?|"
    r"pads?|straps?|kits?|refills?|liners?|hooks?|cleaners?)\b"
)
NOT_STORAGE = re.compile(r"\b(?:tool|lunch|fuse|mail|letter|lock|pill|bread) (?:box(?:es)?|bags?)$")
PLAIN_WORDS = frozenset(
    """a an the i i'd i'm me my we our you your it is are was be can could would will do does want
    wanted need needs looking look search searching find show give get buy recommend suggest
    something anything some any one ones thing things product products please just only best good
    great nice cheap cheaper new now also and or not really very hi hello hey there what which
    instead more options option ideas idea what's whats all every have has got""".split()
)


def _names_something(part: str) -> bool:
    return any(w not in PLAIN_WORDS for w in re.findall(r"[a-z][a-z']+", part))


def _kinds_in(part: str) -> list[tuple[int, int, str]]:
    """The thing itself is the last name in an English phrase: a "gaming mouse" is a mouse."""
    asked = [
        (m.end(), m.start() - m.end(), key)
        for key, words in ALSO_CALLED.items()
        for m in re.finditer(rf"\b(?:{words})\b", part)
    ]
    matches = asked + [
        (m.end(), m.start() - m.end(), k.key) for k in KINDS for m in k.rule.finditer(part)
    ]
    if not matches:
        return []
    end, minus_length, key = min(matches, key=lambda m: (-m[0], m[1]))
    if ACCESSORY.match(part[end:]) or NOT_STORAGE.search(part[:end]):
        return []  # a "microphone stand" is not a microphone, so the words decide
    return [(end + minus_length, end, key)]


def _take_kinds(message: Message, wanted: Wanted) -> None:
    """Only the first part that names a product counts: "stand for a laptop" is a stand."""
    text = message.text
    start = 0
    spans = []
    for stop in [m.span() for m in BREAK.finditer(text)] + [(len(text), len(text))]:
        part_start = start
        for join in [m.span() for m in JOIN.finditer(text[start : stop[0]])] + [
            (stop[0] - start,) * 2
        ]:
            piece = text[part_start : start + join[0]]
            for begin, end, key in _kinds_in(piece):
                spans.append((part_start + begin, part_start + end))
                wanted.kinds.append(key)
            part_start = start + join[1]
        if spans:
            break
        broke_on = text[stop[0] : stop[1]]
        if broke_on.strip(" ;,.!?") and _names_something(text[start : stop[0]]):
            break  # "drone with camera" asks for a drone, which is not a kind this shop knows
        start = stop[1]
    for begin, end in reversed(spans):
        wanted.kind_words = " ".join([message.text[begin:end], wanted.kind_words]).strip()[:80]
        message.text = f"{message.text[:begin]} ; {message.text[end:]}"
    wanted.kinds = list(dict.fromkeys(wanted.kinds))


def _take_categories(message: Message, wanted: Wanted) -> None:
    for shelf in CATEGORIES:
        words = shelf.words + (rf"|{re.escape(shelf.plural)}" if shelf.key != "phones" else "")
        if message.take(rf"\b(?:{words})\b"):
            wanted.categories.append(shelf.key)


def _take_fit(message: Message, wanted: Wanted, models: Iterable[str], shelves: set[str]) -> None:
    """A phone a case must fit, recognised only among the phones the catalogue names."""
    protector = re.search(r"\b(?:screen )?protectors?\b|\btempered glass\b", message.text)
    about_cases = "phone-cases" in shelves or re.search(
        r"\b(?:cases?|covers?|(?:screen )?protectors?|tempered glass)\b", message.text
    )
    if not about_cases:
        return
    words = " ".join(re.findall(r"[a-z0-9]+", message.text))
    found = max((m for m in models if f" {m} " in f" {words} "), key=len, default=None)
    if found:
        message.take(r"\b(?:for )?(?:an? |my |the )?" + r"[^a-z0-9]*".join(found.split()) + r"\b")
        wanted.attributes["compatible_with"] = found
        if "phone-cases" not in shelves:
            wanted.kinds.append("screen-protector" if protector else "phone-case")
        message.take(
            r"\b(?:(?:screen )?protectors?|tempered glass|(?:phone |back )?(?:cases?|covers?))\b"
        )


def _bound(words: str | None, usual: str) -> str:
    if words and re.fullmatch(UPPER, words):
        return "<="
    if words and re.fullmatch(LOWER, words):
        return ">="
    return usual


def _take_numbers(message: Message, wanted: Wanted, usable: set[str], shelves: set[str]) -> None:
    bound = rf"(?:({UPPER}|{LOWER})\s*)?"
    more = r"(?:\s*(?:or more|or above|\+|plus))?"

    def put(key: str, sign: str, value: float) -> None:
        wanted.attributes[key] = (
            f"{sign}{format_number(round(value, 1)) if value >= 1 else round(value, 2)}"
        )

    def simple(key: str, unit: str, usual: str = ">=", scale: float = 1, tail: str = "") -> None:
        if key not in usable:
            return
        found = message.take(rf"{bound}{NUMBER}\s*-?\s*(?:{unit})\b{more}{tail}")
        if found:
            put(key, _bound(found[1], usual), float(found[2].replace(",", "")) * scale)

    for dimension, words in (
        ("width_cm", r"wide|width|in width|across"),
        ("depth_cm", r"deep|depth|in depth|long|length|in length"),
        ("height_cm", r"tall|high|height|in height"),
    ):
        key = (
            "cable_length_m"
            if dimension == "depth_cm" and "cable_length_m" in usable
            else dimension
        )
        if key not in usable:
            continue
        unit = r"(cms?|centimet(?:er|re)s?|mm|m|met(?:er|re)s?|inch(?:es)?|in|\"|ft|feet|foot)"
        found = message.take(rf"{bound}{NUMBER}\s*-?\s*{unit}\s*(?:{words})\b")
        sign, number, name = found.groups() if found else (None, None, None)
        if not found:
            found = message.take(rf"\b(?:{words})\s*(?:of |is )?{bound}{NUMBER}\s*{unit}(?![a-z])")
            sign, number, name = found.groups() if found else (None, None, None)
        if found:
            centimetres = float(number.replace(",", "")) * _in_cm(name)
            usual = ">=" if key == "cable_length_m" else "<="
            put(key, _bound(sign, usual), centimetres / (100 if key == "cable_length_m" else 1))
    if "cable_length_m" in usable and "cable_length_m" not in wanted.attributes:
        found = message.take(rf"{bound}{NUMBER}\s*-?\s*(m|met(?:er|re)s?|ft|feet|foot)\b(?! ?\d)")
        if found:
            value = float(found[2]) * _in_cm(found[3]) / 100
            # Six feet is listed as 1.8 m or 1.83 m, so round down.
            put("cable_length_m", _bound(found[1], ">="), int(value * 10) / 10)
    if "screen_size_in" in usable and shelves & {"tv-mounts", "computer-accessories"}:
        simple(
            "screen_size_in", r"inch(?:es)?|in|\"", tail=r"(?:\s*(?:tvs?|screens?|televisions?))?"
        )
    simple("capacity_l", r"l|lit(?:er|re)s?|ltrs?")
    simple("capacity_l", r"ml|millilit(?:er|re)s?", scale=0.001)
    explicit = re.search(rf"(?:{UPPER}|{LOWER})\s*{NUMBER}\s*-?\s*(?:w|watts?)\b", message.text)
    if shelves != {"lighting"} or explicit:  # a "60 W" bulb usually means as bright as 60 W
        simple("power_w", r"w|watts?")
        simple("power_w", r"kw|kilowatts?", scale=1000)
    simple("battery_capacity_mah", r"mah")
    simple(
        "battery_hours",
        r"hours?|hrs?",
        tail=r"(?:\s*(?:of )?(?:battery(?: life)?|playtime|play time))?",
    )
    simple("lumens", r"lumens?|lm")
    simple("thread_count", r"thread[- ]count|tc")
    simple("pack_count", r"packs?|pcs|pieces")
    if "pack_count" in usable and (found := message.take(rf"\b(?:pack|set) of {NUMBER}\b")):
        put("pack_count", ">=", float(found[1]))
    if "piece_count" in usable and (found := message.take(rf"{NUMBER}[- ]?pieces?\b")):
        put("piece_count", ">=", float(found[1]))
    mass = r"(kgs?|kilos?|kilograms?|g|grams?|lbs?|pounds?)"
    if "max_load_kg" in usable:
        found = message.take(
            rf"(?:holds?|supports?|carry|carries|load(?: of)?|capacity(?: of)?)\s*(?:up ?to |at least )?{NUMBER}\s*{mass}\b"
        )
        if found:
            put("max_load_kg", ">=", float(found[1]) * _in_kg(found[2]))
    if "weight_kg" in usable:
        found = message.take(
            rf"(?:weigh(?:s|ing)?\s*)?({UPPER}|{LOWER})\s*{NUMBER}\s*{mass}\b(?:\s*(?:in )?weight)?"
        )
        if found:
            put("weight_kg", _bound(found[1], "<="), float(found[2]) * _in_kg(found[3]))


def _in_cm(unit: str) -> float:
    if unit.startswith(("cm", "centi")):
        return 1
    if unit == "mm":
        return 0.1
    if unit.startswith(("in", '"')):
        return 2.54
    return 30.48 if unit.startswith("f") else 100


def _in_kg(unit: str) -> float:
    if unit.startswith("k"):
        return 1
    return 0.4536 if unit.startswith(("lb", "pound")) else 0.001


def _take_flags(message: Message, wanted: Wanted, usable: set[str]) -> None:
    for key, words in FLAGS.items():
        if key not in usable:
            continue
        if message.take(rf"\b{REMOVE}\s+(?:the |my )?(?:{words})(?: requirement| filter)?\b"):
            wanted.cleared.append(key)
        elif message.take(rf"\b{NEGATIVE}[\s-]+(?:support |any )?(?:{words})(?![a-z0-9])"):
            wanted.attributes[key] = "no"
        elif message.take(
            rf"(?<![a-z0-9-])(?:{words})(?![a-z0-9])(?: support| connectivity| enabled)?"
        ):
            wanted.attributes[key] = "yes"
    if "wireless" in usable and message.take(rf"\b(?:{WIRED})\b"):
        wanted.attributes["wireless"] = "no"


def _take_choices(message: Message, wanted: Wanted, usable: set[str], known: bool) -> None:
    for key, options in CHOICES.items():
        if key not in usable or (key in NEEDS_SHELF and not known):
            continue
        plain = re.sub(r"_(?:cm|kg)$", "", key)
        name = r"colou?rs?" if key == "colour" else plain.replace("_", " ")
        if message.take(rf"\b(?:{REMOVE})\s+(?:the |my )?{name}(?: requirement| filter)?\b"):
            wanted.cleared.append(key)
            continue
        found: list[str] = []
        for value, words in options.items():
            if message.take(rf"\b{NEGATIVE}\s+(?:{words})\b"):
                wanted.notes.append(
                    f"I can ask for a {name_of(key)}, but I can't rule one out yet."
                )
            elif message.take(
                rf"\b(?:(?:light|dark|bright|pale)[ -])?(?:{words})\b(?:[- ]colou?red)?(?: resolution)?(?:[- ]sized?)?"
            ):
                found += value.split("|")
        if found:
            wanted.attributes[key] = "|".join(dict.fromkeys(found))


def name_of(key: str) -> str:
    return {"colour": "colour", "material": "material"}.get(key, key.replace("_", " "))


def read(message: Message, models: Iterable[str], current: Sequence[str]) -> Wanted:
    """`current` is the shelves already being looked at, which a follow-up message refers to."""
    wanted = Wanted()
    shelves = set(current)
    _take_fit(message, wanted, models, shelves)
    fitted = bool(wanted.kinds)
    for name, words in (("battery", BATTERY), ("lightweight", LIGHT)):
        if name == "battery" and not (shelves or re.search(r"\bbattery", message.text)):
            continue
        if message.take(rf"\b(?:{words})\b"):
            wanted.preferences.append(name)
    every = {k for shelf in CATEGORIES if shelf.key != "phones" for k in shelf.attributes}
    # Phrases that contain a product's name but describe a feature: "dishwasher safe plates".
    early = every & {"dishwasher_safe", "induction", "bulb_included", "microphone"}
    _take_flags(message, wanted, early)
    small = message.take(rf"\b(?:{SMALL})\b")
    if small:
        wanted.preferences.append("compact")
    if not fitted:
        _take_kinds(message, wanted)
    if not wanted.kinds:
        _take_categories(message, wanted)
    named = {BY_KIND[k].category for k in wanted.kinds} or set(wanted.categories)
    shelves = named or shelves
    usable = {k for s in shelves for k in BY_CATEGORY[s].attributes} if shelves else every
    usable = usable | {"compatible_with"}
    for key in [k for k in wanted.attributes if k not in usable]:
        if shelves:
            del wanted.attributes[key]
            wanted.notes.append(
                f"{FEATURE_NAMES.get(key, key)} isn't something this catalogue records for "
                f"{' or '.join(BY_CATEGORY[s].plural for s in sorted(shelves))}, so I left it out."
            )
    _take_numbers(message, wanted, usable, shelves)
    _take_flags(message, wanted, usable - early)
    _take_choices(message, wanted, usable | {"condition"}, bool(shelves))
    return wanted


FEATURE_NAMES = {
    "dishwasher_safe": "Dishwasher safety",
    "induction": "Induction use",
    "bulb_included": "An included bulb",
    "microphone": "A microphone",
}


def fields_in(text: str) -> list[str]:
    """The facts a message names. "Bluetooth version" is that fact, not also "Bluetooth"."""
    found = {
        key: [m.span() for m in re.finditer(rf"\b(?:{words})\b", text)]
        for key, words in FIELD_WORDS.items()
    }
    spans = {span for matches in found.values() for span in matches}
    return [
        key
        for key, matches in found.items()
        if any(
            not any(a <= start and end <= b and (a, b) != (start, end) for a, b in spans)
            for start, end in matches
        )
    ]
