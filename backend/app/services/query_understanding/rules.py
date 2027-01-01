"""Deterministic interpreter. It needs no model and is the default.

Each rule removes the words it used, so "under 180 grams" cannot also be read as a budget, and
whatever is left becomes the text for lexical and semantic search.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from functools import cached_property

from app.services.catalogue.fields import normalize_text
from app.services.query_understanding import shelves
from app.services.query_understanding.interpretation import Interpretation

NUMBER_WORDS = {
    word: number
    for number, word in enumerate(
        "one two three four five six seven eight nine ten".split(), start=1
    )
} | {"single": 1}
COUNT = r"(\d{1,2}|" + "|".join(NUMBER_WORDS) + r")"
MAX_RESULTS = 50

# Brands shoppers may name that the catalogue may not stock. Recognising them lets the shop say
# so instead of showing unrelated phones.
WELL_KNOWN_BRANDS = (
    "Samsung",
    "Apple",
    "Xiaomi",
    "Redmi",
    "OnePlus",
    "Realme",
    "Vivo",
    "Oppo",
    "Motorola",
    "Nokia",
    "Google",
    "Nothing",
    "Poco",
    "iQOO",
    "Infinix",
    "Tecno",
    "Lava",
    "Honor",
    "Huawei",
    "Sony",
    "Asus",
)
PRODUCT_LINES = {"iphone": "Apple", "iphones": "Apple", "galaxy": "Samsung", "pixel": "Google"}

REMOVE = r"(?:remove|forget|clear|drop|ignore|cancel|delete|lose|without any|no longer (?:need|want|care about))"
NOT_NEEDED = (
    r"(?:is |are )?(?:not (?:required|needed|necessary|important|a must)|optional|"
    r"does ?n[o']?t matter|do ?n[o']?t matter|no longer (?:needed|required|matters))"
)
NEGATIVE = r"(?:without|no|not|non|exclude|excluding|minus|lacking|does ?n[o']?t have)"
UPPER = (
    r"(?:under|below|less than|lower than|maximum(?: of)?|max(?:imum)?|within|up ?to|"
    r"at most|no more than|not more than|not over|cheaper than|lighter than|<=?)"
)
LOWER = r"(?:at least|minimum(?: of)?|min|above|over|more than|greater than|from|>=?)"
CURRENCY = r"(?:₹|rs\.?|inr|rupees?)"
AMOUNT = r"(\d[\d,]*(?:\.\d+)?)\s*(k|thousand|lakhs?|lacs?)?"
NOT_A_UNIT = r"(?!\s*(?:\d|,\d|\.\d|g\b|gm|gram|gb|tb|mah|hz|mp\b|megapixel|inch|w\b|watt|month|day|%|k\b|kg|kilo|cm|mm\b|m\b|met(?:er|re)|ft\b|feet|foot|l\b|lit(?:er|re)|ml\b|hours?\b|hrs?\b|lumens?|lbs?\b|pounds?|pieces?|packs?))"

FLAGS = {
    "supports_5g": r"5\s?g",
    "supports_nfc": r"nfc|contactless payments?|tap to pay",
    "wireless_charging": r"wireless charging|wireless charger",
    "dual_sim": r"dual[ -]?sim|two sims?",
}
# Field names used by "remove my budget" and by questions such as "does it have NFC?".
FIELD_WORDS = {
    "price": r"budget|price(?: limit)?|cost|how much",
    "ram_gb": r"ram",
    "storage_gb": r"storage|internal memory",
    "battery_mah": r"battery(?: capacity| size| life)?",
    "refresh_rate": r"refresh rate|display|screen",
    "main_camera_mp": r"camera|megapixels?",
    "weight_g": r"weight|heavy|weigh",
    "supports_5g": FLAGS["supports_5g"],
    "supports_nfc": FLAGS["supports_nfc"],
    "wireless_charging": FLAGS["wireless_charging"],
    "dual_sim": FLAGS["dual_sim"],
    "water_resistance": r"water[ -]?(?:resistance|resistant|proof)|ip ?(?:rating|\d\d)",
    "availability": r"in stock|availability|available|stock",
    "processor_tier": r"processor(?: tier)?|chip(?:set)?",
    "warranty_months": r"warranty",
    "delivery_days": r"delivery|shipping",
}
FIELD_CONSTRAINTS = {
    "price": ("max_price", "min_price"),
    "ram_gb": ("min_ram_gb",),
    "storage_gb": ("min_storage_gb",),
    "battery_mah": ("min_battery_mah",),
    "refresh_rate": ("min_refresh_rate",),
    "main_camera_mp": ("min_main_camera_mp",),
    "weight_g": ("max_weight_g",),
    "supports_5g": ("supports_5g",),
    "supports_nfc": ("supports_nfc",),
    "wireless_charging": ("wireless_charging",),
    "dual_sim": ("dual_sim",),
    "water_resistance": ("water_resistance",),
    "availability": ("in_stock",),
}
FIELD_PREFERENCE = {
    "battery_mah": "battery",
    "main_camera_mp": "camera",
    "refresh_rate": "display",
    "weight_g": "lightweight",
    "processor_tier": "performance",
}
PREFERENCES = {
    "battery": r"battery(?: life| capacity| backup)?|long[- ]lasting",
    "camera": r"cameras?|photos?|photography|pictures|selfies?",
    "performance": r"performance|gaming|games?|processor|powerful|speed|fast(?!\s*(?:wired |wireless )?charg)",
    "display": r"display|screen|refresh rate|smooth(?:er|est)? (?:screen|display)",
    "lightweight": r"light[- ]?weight|lighter|light(?= phone)|compact|weight",
}
# These words also describe features in the product text, so retrieval should still see them.
KEEP_FOR_SEARCH = re.compile(r"camera|photo|picture|selfie|gaming|game|compact", re.I)

SORT_BY = r"(?:sort|order|rank|arrange)(?:ed)?(?: (?:it|them|these|those|(?:the )?(?:results?|phones?|products?|list)))? by (?:the )?"

SORTS = (
    (
        "price_high",
        r"(?:the )?(?:most expensive|highest[- ]priced?|highest price|costliest|price[: ]+high to low)",
    ),
    (
        "price_low",
        r"(?:the )?(?:cheapest|lowest[- ]priced?|lowest price|price[: ]+low to high|"
        r"(?:show (?:me )?)?(?:some )?(?:cheaper|more affordable)(?: alternatives?| options?| ones?| phones?)?)",
    ),
    (
        "battery_high",
        r"(?:the )?(?:highest battery capacity|(?:largest|biggest|highest) battery(?: capacity)?|(?:highest|most) mah)",
    ),
    ("weight_low", r"(?:the )?(?:lightest|lowest weight)"),
    ("width_low", r"(?:the )?narrowest"),
    ("capacity_high", r"(?:the )?(?:largest|biggest|highest) capacity"),
    ("power_high", r"(?:the )?(?:most powerful|highest (?:power|wattage))"),
    (
        "display_high",
        r"(?:the )?(?:highest (?:display )?refresh(?: rate)?|smoothest (?:display|screen))",
    ),
)
# "sort by battery" names a field. Checked first, so "sort" is never left as a search word.
SORT_FIELDS = (
    (
        "price_high",
        r"(?:highest price|most expensive|costliest|price[,: ]+(?:high(?:est)?(?: to low| first)?|descending))",
    ),
    (
        "price_low",
        r"(?:price(?:[,: ]+(?:low(?:est)?(?: to high| first)?|ascending))?|lowest price|cheapest|cost)",
    ),
    ("battery_high", r"(?:(?:largest |biggest |highest )?battery(?: capacity| size| life)?|mah)"),
    ("weight_low", r"(?:weight|lightest)"),
    ("display_high", r"(?:(?:highest )?refresh(?: rate)?|display|screen)"),
    ("capacity_high", r"(?:(?:largest |biggest |highest )?(?:capacity|size))"),
    ("power_high", r"(?:(?:highest )?(?:power|watt(?:s|age)))"),
    ("width_low", r"(?:width|narrowest)"),
)
# Agreeing to drop the requirement that ruled everything out, as the last reply offered.
RELAX = re.compile(
    r"(?:(?:yes|yeah|yep|sure|ok(?:ay)?)[, ]*)?(?:please )?(?:drop|remove|ignore|forget|skip) "
    r"(?:it|that|this|that one)(?: please| then)?"
    r"|(?:yes|yeah|yep|sure|go ahead|yes please|please do|yes,? show (?:me )?them|show (?:me )?them anyway)"
)
SIMILAR = re.compile(
    r"(?:show me |find |find me |give me |any |some )*(?:something |anything |ones? |products? )?"
    r"(?:similar|alike)(?: (?:ones?|products?|things?|items?|options?))?(?: please)?"
)
RANKED = r"(?:cheapest|most expensive|lowest priced|highest priced|lightest|best)"

FILLER = frozenset(
    """a about actually all also am an and any anything are as at be best better but can care
    cellphone cellphones could decent device devices else everything excellent find first for from
    get give good great handset handsets has have having hello help hey hi i i'd i'll i'm in is it
    it's its just kindly let like list little look looking love make matching matter matters maybe
    me mobile mobiles more most much must my need needed needs nice no not now of ok okay on one
    ones only option options or other over phone phones please prefer preferably prioritise
    prioritize product products really recommend recommendation recommendations recommended
    required requirement results search see shop should show smartphone smartphones so some
    something specific strong suggest sure than that the then there these thing things this those
    to too top under up us use using very want wants well what which will with work would yes you
    your instead made rather don't dont do does again please. decent budget price priority priced item items goods stuff kind type sort buy purchase
    """.split()
)
GREETINGS = re.compile(r"(?:hi+|hello|hey|good (?:morning|afternoon|evening))(?: there| shoppie)?")
THANKS = re.compile(
    r"(?:thanks?(?: you)?(?: so much| a lot)?|thankyou|thx|appreciate it)(?: shoppie)?"
)
RESET = re.compile(
    r"\b(?:start (?:over|again|afresh)|reset(?: everything| all)?|new search|"
    r"(?:clear|remove|forget) (?:everything|all(?: (?:my |the )?(?:filters|requirements))?))\b"
)


@dataclass(frozen=True)
class Vocabulary:
    """What the catalogue contains, loaded from the database."""

    brands: Sequence[str] = ()
    titles: Sequence[tuple[str, str]] = ()  # (product id, title)
    guide_terms: Sequence[str] = ()
    categories: Sequence[str] = ("phones",)
    ordinary_brands: frozenset[str] = frozenset()  # brand names that are also plain words
    phone_models: frozenset[str] = frozenset()  # phones that listed cases fit

    @property
    def phones_only(self) -> bool:
        return set(self.categories) <= {"phones"}

    @cached_property
    def names(self) -> dict[str, dict[str, list[str]]]:
        """Every way to name a product: name -> product line -> its versions."""
        names: dict[str, dict[str, list[str]]] = {}
        brands: dict[str, list[str]] = {}
        for brand in self.brands:
            text = normalize_text(brand) + " "
            brands.setdefault(text.split(" ")[0], []).append(text)
        for product_id, title in self.titles:
            full = normalize_text(title)
            phone = VARIANT.sub("", full)
            short = re.sub(r" [45]g$", "", phone)
            forms = {phone, short}
            for prefix in brands.get(full.split(" ")[0], ()):
                forms |= {
                    f.removeprefix(prefix)
                    for f in (phone, short)
                    if re.search(r"\d", f) or len(f.split()) >= 5
                }
            names.setdefault(full, {}).setdefault(full, []).append(product_id)
            for form in forms - {full}:
                names.setdefault(form, {}).setdefault(phone, []).append(product_id)
        return names

    @cached_property
    def full_names(self) -> frozenset[str]:
        return frozenset(normalize_text(t) for _, t in self.titles)


@dataclass
class _Text:
    """The message with used words blanked out."""

    text: str
    result: Interpretation = field(default_factory=Interpretation)

    def take(self, pattern: str) -> re.Match[str] | None:
        match = re.search(pattern, self.text)
        if match:
            self.text = self.text[: match.start()] + " ; " + self.text[match.end() :]
        return match


def _money(number: str, scale: str | None) -> int:
    factor = 1000 if scale in ("k", "thousand") else 100_000 if scale else 1
    return round(float(number.replace(",", "")) * factor)


def _count(text: str) -> int:
    return int(text) if text.isdigit() else NUMBER_WORDS[text]


# "6GB/128GB", "(8GB RAM + 256GB)" or "256GB" at the end of a shop's product name.
VARIANT = re.compile(r"(?: \d{1,2} ?gb(?: ram)?)?(?: \d{2,4} ?gb| \d ?tb)(?: storage)?$")
# Words that turn a model name into a different phone: "Edge 60" is not "Edge 60 Pro".
OTHER_MODEL = r"(?![^a-z0-9]*(?:pro|plus|ultra|lite|power|turbo|fusion|neo|se|fe|mini)\b)"


def _find_products(message: _Text, vocabulary: Vocabulary) -> list[str]:
    """Longest names first, so "Pro Max" is not mistaken for "Pro".

    Shoppers leave out the memory size, "5G" and sometimes the brand. A name without its memory
    size means every size of that one phone. Any other shared short name is ambiguous, so unused.
    """
    names = vocabulary.names
    text = message.text
    # A quick look at the first two words rules out almost every name in a large catalogue.
    possible = [name for name in names if all(word in text for word in name.split(" ", 2)[:2])]
    found: list[tuple[int, str]] = []
    for name in sorted(possible, key=len, reverse=True):
        if len(names[name]) != 1 or " " not in name:
            continue
        (products,) = names[name].values()
        if name in vocabulary.full_names and len(products) > 1:
            continue  # two records with the same full name
        pattern = r"\b" + r"[^a-z0-9]*".join(map(re.escape, name.split())) + r"\b" + OTHER_MODEL
        match = re.search(pattern, message.text)
        if match:
            found += [(match.start(), product) for product in products]
            blank = " " * (match.end() - match.start())
            message.text = message.text[: match.start()] + blank + message.text[match.end() :]
    return [product_id for _, product_id in sorted(found)]


def _money_rules(message: _Text) -> None:
    result = message.result
    between = message.take(
        rf"(?:between|from)\s*{CURRENCY}?\s*{AMOUNT}\s*(?:and|to|-)\s*{CURRENCY}?\s*{AMOUNT}{NOT_A_UNIT}"
    )
    if between:
        low, low_scale, high, high_scale = between.groups()
        # "15 to 25k" means 15k to 25k, but "15000 to 25k" does not.
        shared = high_scale if float(low.replace(",", "")) < 1000 else None
        result.set_constraints["min_price"] = _money(low, low_scale or shared)
        result.set_constraints["max_price"] = _money(high, high_scale)
        return
    upper = message.take(
        rf"{UPPER}\s*(?:a |my )?(?:budget (?:of )?)?({CURRENCY})?\s*{AMOUNT}{NOT_A_UNIT}\s*({CURRENCY})?"
    )
    if not upper:
        upper = message.take(
            rf"(?:budget|price)(?: limit)?(?: is| of| to| now|:)*\s*(?:around |about |under )?"
            rf"({CURRENCY})?\s*{AMOUNT}{NOT_A_UNIT}\s*({CURRENCY})?"
        )
    if upper:
        currency, number, scale, trailing = upper.groups()
        value = _money(number, scale)
        if value < 1000 and not (currency or trailing or scale):
            result.clarification = (
                f"Did you mean a price of ₹{value}, or a weight of {value} g?"
                if value >= 100
                else f"Is {value} a price in rupees? For example, ₹{value},000."
            )
            return
        result.set_constraints["max_price"] = value
    lower = message.take(rf"{LOWER}\s*({CURRENCY})\s*{AMOUNT}{NOT_A_UNIT}") or message.take(
        rf"{LOWER}\s*()(\d[\d,]{{4,}}|\d+(?:\.\d+)?(?=\s*k\b))\s*(k)?{NOT_A_UNIT}"
    )
    if lower:
        result.set_constraints["min_price"] = _money(lower.group(2), lower.group(3))
    about = message.take(
        rf"(?:around|about|approx(?:imately)?|roughly|near)\s*{CURRENCY}?\s*{AMOUNT}{NOT_A_UNIT}"
    )
    bare = (
        None
        if about
        else message.take(rf"{CURRENCY}\s*{AMOUNT}{NOT_A_UNIT}(?:\s*(?:budget|max))?")
        or message.take(rf"\b{AMOUNT}{NOT_A_UNIT}\s*(?:{CURRENCY}|budget)\b")
    )
    found = about or bare
    if found and "max_price" not in result.set_constraints and not lower:
        value = _money(found.group(1), found.group(2))
        if value >= 1000:
            result.set_constraints["max_price"] = value
            result.notes.append("I used that amount as the most you want to spend.")


def _spec_rules(message: _Text) -> None:
    result = message.result
    size = r"(\d{1,4})\s*(gb|tb)"

    unsupported = message.take(rf"{UPPER}\s*{size}\s*(?:of )?(?:ram|storage)?")
    if unsupported:
        result.notes.append("I can set a minimum for RAM and storage, but not a maximum.")

    def gigabytes(number: str, unit: str) -> int:
        # 1000, not 1024, so phones listed either way as 1 TB qualify.
        return int(number) * (1000 if unit == "tb" else 1)

    lead = rf"(?:{LOWER}\s*)?"
    more = r"(?:\s*(?:or more|or higher|or above|\+|plus))?"
    for name, word in (
        ("min_ram_gb", r"ram"),
        ("min_storage_gb", r"(?:internal )?(?:storage|memory|rom)"),
    ):
        found = message.take(
            rf"{lead}{size}{more}\s*(?:of )?{word}\b(?:\s*or more)?"
        ) or message.take(rf"\b{word}(?: of| to| is|:)*\s*{lead}{size}{more}")
        if found:
            result.set_constraints[name] = gigabytes(*found.groups())
    pair = message.take(r"\b(\d{1,2})\s*(?:gb)?\s*[/+]\s*(\d{2,4})\s*gb\b")
    if pair:
        result.set_constraints["min_ram_gb"] = int(pair.group(1))
        result.set_constraints["min_storage_gb"] = int(pair.group(2))
    for _ in range(2):
        alone = message.take(rf"{lead}{size}\b{more}")
        if alone:
            value = gigabytes(*alone.groups())
            name = "min_storage_gb" if value >= 32 else "min_ram_gb"
            result.set_constraints.setdefault(name, value)

    for name, unit in (
        ("min_battery_mah", r"mah"),
        ("min_refresh_rate", r"(?:hz|hertz)"),
        ("min_main_camera_mp", r"(?:mp|megapixels?)"),
    ):
        found = message.take(
            rf"(?:battery |camera |display )?{lead}(\d[\d,]*)\s*{unit}\b{more}"
            r"(?:\s*(?:battery(?: capacity)?|camera|display|screen|refresh rate))?"
        )
        if found:
            result.set_constraints[name] = int(found.group(1).replace(",", ""))

    weight = message.take(
        rf"(?:weigh(?:s|ing)?\s*)?{UPPER}\s*(\d{{2,4}})\s*(?:g|gm|grams?)\b(?:\s*weight)?"
    )
    if weight:
        result.set_constraints["max_weight_g"] = int(weight.group(1))
    rating = message.take(
        r"\bip\s?([0-6x][0-9x])\b(?:\s*(?:or (?:better|higher|above)|rat(?:ing|ed)))?"
    )
    if rating:
        result.set_constraints["water_resistance"] = "IP" + rating.group(1).upper()
    elif message.take(r"\bwater[ -]?(?:resistant|resistance|proof)\b"):
        result.clarification = (
            "How much water protection do you need? IP54 covers splashes, and IP67 or IP68 "
            "covers being under water for a short time."
        )
    _stock_rule(message)


def _stock_rule(message: _Text) -> None:
    if message.take(
        r"\b(?:only )?(?:in[ -]stock|(?:readily |currently )?available)(?: only| now)?\b"
    ):
        message.result.set_constraints["in_stock"] = True


def _flag_rules(message: _Text) -> None:
    result = message.result
    for name, word in FLAGS.items():
        if message.take(
            rf"\b(?:{REMOVE}\s+(?:the |my )?(?:{word})(?: requirement| filter)?"
            rf"|(?:with or without)\s+(?:{word})"
            rf"|(?:do ?n[o']?t|no longer) (?:need|care about|require)\s+(?:{word})"
            rf"|(?:{word})\s+{NOT_NEEDED})"
        ):
            result.clear_constraints.append(name)
        elif message.take(rf"\b{NEGATIVE}[\s-]+(?:support |any )?(?:{word})\b(?: support)?"):
            result.set_constraints[name] = False
        elif message.take(rf"\b(?:{word})\b(?: support| connectivity| required| compatible)?"):
            result.set_constraints[name] = True


def _brand_rules(message: _Text, vocabulary: Vocabulary) -> None:
    result = message.result
    stocked = {spelling: b for b in vocabulary.brands for spelling in _spellings(b)}
    known = {**{b.lower(): b for b in WELL_KNOWN_BRANDS}, **stocked}
    thing = r"phones?"
    if vocabulary.phones_only:
        for word, brand in PRODUCT_LINES.items():
            known.setdefault(word, known[brand.lower()])
        # "Nothing", "Honor" and "Google" are also ordinary words, so those must sit next to
        # "phone" or "only".
        ordinary = {"nothing", "honor", "google", "apple"} - set(stocked)
    else:
        # "Samsung charger" asks what it fits, so a brand nobody stocks needs "only" or "from".
        thing = r"(?:brand|products?|items?|ones?)"
        ordinary = (set(known) - set(stocked)) | vocabulary.ordinary_brands
    names = "|".join(sorted(map(re.escape, set(known) - ordinary), key=len, reverse=True))
    if ordinary:
        words = "|".join(sorted(map(re.escape, ordinary), key=len, reverse=True))
        cue = r"(?<=only )|(?<=from )|(?<=by )|(?<=except )|(?<=brand )"
        names += rf"|(?:{words})(?= {thing}\b)|(?:{'(?<=only )' if vocabulary.phones_only else cue})(?:{words})\b"
    names = names.removeprefix("|")
    series = rf"(?:{names})(?:(?:\s*,\s*|\s+(?:or|and)\s+)(?:{names}))*"

    if message.take(
        r"\b(?:any brand|all brands|brand (?:does ?n[o']?t matter|is not important)"
        rf"|{REMOVE} (?:the |my )?brand(?: filter| requirement)?)\b"
    ):
        result.clear_constraints += ["brands_include", "brands_exclude"]
    removed = message.take(rf"\b{REMOVE}\s+(?:the )?({series})\b")
    excluded = removed or message.take(
        rf"\b(?:except|exclude|excluding|not|no|without|avoid|anything but|other than|don'?t want)"
        rf"\s+(?:from |by |any )?({series})\b(?: {thing})?"
    )
    included = message.take(rf"\b(?:only |just )?(?:from |by )?({series})\b(?: only| {thing})?")

    def read(text: str) -> list[str]:
        every = "|".join(sorted(map(re.escape, known), key=len, reverse=True))
        return list(dict.fromkeys(known[m] for m in re.findall(rf"\b(?:{every})\b", text)))

    if excluded:
        result.set_constraints["brands_exclude"] = read(excluded.group(1))
    if included:
        result.set_constraints["brands_include"] = read(included.group(1))


def _spellings(brand: str) -> set[str]:
    name = brand.lower()
    found = {name, name.replace("&", "and")}
    if name == "amazon basics":
        found.add("amazonbasics")
    return found


def _removal_rules(message: _Text) -> None:
    """Handle "remove my budget", "forget the RAM and storage" and "any price"."""
    result = message.result
    if message.take(
        r"\b(?:any (?:price|budget)|no (?:budget|price)(?: limit)?|price (?:is )?no (?:bar|object))\b"
    ):
        result.clear_constraints += FIELD_CONSTRAINTS["price"]
    words = "|".join(f"(?:{w})" for w in FIELD_WORDS.values())
    removal = message.take(
        rf"\b(?:{REMOVE}|do ?n[o']?t care about|not (?:interested in|worried about))\s+(?:about )?(?:the |my |any )?"
        rf"((?:{words})(?:\s*(?:,|and|or)\s*(?:the |my )?(?:{words}))*)"
        r"(?:\s+(?:limit|restriction|requirement|filter|preference|constraint)s?)?"
    )
    if not removal:
        removal = message.take(
            rf"\b((?:{words})(?:\s*(?:,|and|or)\s*(?:{words}))*)\s+{NOT_NEEDED}\b"
        )
    if removal:
        for name, pattern in FIELD_WORDS.items():
            if re.search(rf"\b(?:{pattern})\b", removal.group(1)):
                result.clear_constraints += FIELD_CONSTRAINTS.get(name, ())
                if name in FIELD_PREFERENCE:
                    result.remove_preferences.append(FIELD_PREFERENCE[name])


def _apply_wanted(message: _Text, wanted: shelves.Wanted) -> None:
    """Put what was read about the product and its features into the interpretation."""
    result = message.result
    if wanted.kinds:
        result.set_constraints["kinds"] = wanted.kinds
        result.kind_words = wanted.kind_words
    elif wanted.categories:
        result.set_constraints["categories"] = wanted.categories
    if wanted.attributes:
        result.set_constraints["attributes"] = wanted.attributes
    for key, words in shelves.FIELD_WORDS.items():
        if message.take(
            rf"\b(?:{REMOVE}|any)\s+(?:the |my )?(?:{words})(?: limit| requirement| filter)?\b"
        ):
            wanted.cleared.append(key)
    result.clear_constraints += [f"attributes.{key}" for key in wanted.cleared]
    result.add_preferences += [p for p in wanted.preferences if p not in result.add_preferences]
    result.notes += wanted.notes


def _sort_rules(message: _Text) -> None:
    result = message.result
    for name, label in (*((n, SORT_BY + f) for n, f in SORT_FIELDS), *SORTS):
        if message.take(rf"\b{label}\b"):
            result.sort_by = name
            break
    message.take(rf"\b{SORT_BY}")  # a field there is no order for, such as the camera


def _preference_rules(message: _Text) -> None:
    result = message.result
    original = message.text
    _sort_rules(message)
    found: list[tuple[int, str]] = []
    for name, pattern in PREFERENCES.items():
        match = re.search(rf"\b(?:{pattern})\b", message.text)
        if match:
            found.append((match.start(), name))
    # "camera over battery": the first one matters, the second is what it is being compared with.
    over = re.search(r"\b(?:over|rather than|instead of|more than)\b", original)
    result.replace_preferences = bool(found) and bool(
        re.search(r"\binstead\b|\brather than\b", original)
    )
    if over and result.replace_preferences:
        found = [item for item in found if item[0] < over.start()] or found
    result.add_preferences = [name for _, name in sorted(found)]
    result.prioritise = bool(
        result.add_preferences
        and re.search(
            r"\bpriorit|\bmatters?\b|\bmost important\b|\bfirst\b|\bcare more\b|\babove all\b",
            original,
        )
    )


def _limit_rules(message: _Text) -> None:
    result = message.result
    if message.take(r"\b(?:show|display|list|see)\s+(?:me\s+)?all\b|\ball (?:matching|eligible)\b"):
        result.limit = MAX_RESULTS
        return
    for pattern in (
        rf"\b(?:top|first|show|give|display|list|only|just)\s+(?:me\s+)?(?:the\s+)?{COUNT}\b(?!\s*(?:gb|tb|g\b|mah|mp|hz|k\b|,|\d))",
        rf"\b{RANKED}\s+{COUNT}\b(?!\s*(?:gb|tb|g\b|mah|mp|hz|k\b|,|\d))",
        rf"\b{COUNT}(?=\s+{RANKED}\b)",
    ):
        match = re.search(pattern, message.text)
        if match:
            result.limit = max(1, min(_count(match.group(1)), MAX_RESULTS))
            start, end = match.span(1)
            message.text = message.text[:start] + " " + message.text[end:]
            return


def _topic(text: str) -> str:
    """What a question is about, to look for in the listing's own words."""
    skip = FILLER | {"first", "second", "third", "come", "comes", "many", "long", "big", "itself"}
    words = [w for w in re.findall(r"[a-z0-9][a-z0-9-]*", text) if w not in skip and len(w) > 2]
    return " ".join(words[:8])


def _fields_in(text: str) -> list[str]:
    return [name for name, pattern in FIELD_WORDS.items() if re.search(rf"\b(?:{pattern})\b", text)]


# Left out of the shop on purpose. Without this, "running shoes" would come back as shoe racks.
NOT_SOLD = re.compile(
    r"\b(?:clothes|clothing|apparel|shirts?|t-?shirts?|dress(?:es)?|skirts?|jeans|trousers|leggings|hoodies?|sweaters?|jackets?|lingerie|underwear|socks?|pyjamas?|pajamas?|kurtas?|sarees?|shoes?|sneakers?|trainers|sandals?|slippers?|necklaces?|earrings?|bracelets?|handbags?)\b"
)
NOT_SOLD_BUT = re.compile(
    r"\b(?:racks?|hangers?|organi[sz]ers?|storage|cabinets?|bench(?:es)?|shel(?:f|ves)|hooks?|stands?|trees?|trays?|box(?:es)?|closets?|baskets?|bins?|covers?|irons?|steamers?|rails?|bags?|dryers?|drying|airers?|for)\b"
)


def interpret(
    text: str,
    vocabulary: Vocabulary,
    last_results: Sequence[str] = (),
    current: Sequence[str] = (),
) -> Interpretation:
    """`current` is the categories already being looked at, for follow-ups such as "in black"."""
    thing = "phone" if vocabulary.phones_only else "product"
    lowered = re.sub(r"[’`]", "'", re.sub(r"\s+", " ", text.lower())).strip()
    bare = lowered.strip(" .!?,")
    if not bare:
        return Interpretation("clarify", clarification=f"What kind of {thing} are you looking for?")
    if GREETINGS.fullmatch(bare):
        return Interpretation("greeting")
    if THANKS.fullmatch(bare):
        return Interpretation("thanks")

    message = _Text(lowered)
    result = message.result
    reset = message.take(RESET.pattern)
    products = _find_products(message, vocabulary)
    fields = _fields_in(message.text)
    if not vocabulary.phones_only:
        fields = list(dict.fromkeys([*fields, *shelves.fields_in(message.text)]))
    question = bool(
        re.match(
            r"(?:does|do|is|are|has|have|can|what|what's|whats|how|which|why|tell me|explain)\b",
            bare,
        )
    )

    # "compare the first two", "which of these has the better battery?"
    compare = re.search(
        r"\b(?:compare|comparison|differences?|versus|vs|trade[- ]?offs?)\b", lowered
    )
    which = re.search(r"\bwhich (?:one|of (?:these|those|them))\b", lowered)
    # "what about the battery?" asks about the phones just shown. "what about 20,000?" does not.
    about_them = bool(
        re.match(r"(?:and |what about|how about)", bare) and fields and not re.search(r"\d", bare)
    )
    cheaper = bool(re.search(r"\b(?:cheaper|less expensive|more affordable)\b", lowered))

    alike = re.search(
        r"\b(?:similar|alternatives?|instead of|comparable|other phones like|(?:something|anything|phones?) like)\b",
        lowered,
    )
    # "cheaper alternatives" on its own changes the order of the current search instead.
    this = re.search(r"\b(?:like|to|than|instead of) (?:it|this|that)(?: one| phone)?\b", lowered)
    if len(products) == 1 and (alike or cheaper):
        return Interpretation("similar", product_ids=products, cheaper=cheaper)
    if not products and this and last_results and (alike or cheaper):
        return Interpretation("similar", product_ids=[last_results[0]], cheaper=cheaper)
    if last_results and not products and SIMILAR.fullmatch(bare):
        return Interpretation("similar", product_ids=[last_results[0]])
    if compare or ((which or about_them) and last_results):
        if len(products) < 2 and last_results:
            count = re.search(rf"\b(?:first|top|these|those|the)\s+{COUNT}\b", lowered)
            wanted = min(_count(count.group(1)) if count else 3, 3)
            products = list(dict.fromkeys([*products, *last_results]))[: max(wanted, 2)]
        if cheaper and "price" not in fields:
            fields = ["price", *fields]
        if len(products) >= 2:
            return Interpretation("compare", product_ids=products[:3], fields=fields)
        if compare:
            return Interpretation(
                "clarify",
                clarification=f"Which {thing}s should I compare? Name two or three, or search first.",
            )
    if which and not last_results and not products and fields:
        return Interpretation(
            "clarify",
            clarification=f"I have no {thing}s in front of me to weigh up. Tell me what you need, "
            "or name two to compare.",
        )
    if products and re.match(r"why\b", bare):
        return Interpretation("explain", product_ids=products[:1])
    if about_them and last_results and not products:
        return Interpretation("product_question", product_ids=[last_results[0]], fields=fields)
    if products and (question or fields):
        return Interpretation(
            "product_question",
            product_ids=products[:3],
            fields=fields,
            search_text="" if vocabulary.phones_only else _topic(message.text),
        )
    if question and not products:
        term = next(
            (t for t in vocabulary.guide_terms if re.search(rf"\b{re.escape(t)}\b", lowered)), None
        )
        about = re.search(
            r"\b(?:mean|means|meaning|what is|what's|whats|what are|explain|how does|how do|why does)\b",
            lowered,
        )
        shown = last_results and re.search(
            r"\b(?:the (?:first|second|third)(?: one)?|this (?:one|product|phone)|its?)\b", lowered
        )
        if (
            term
            and about
            and not shown
            and not re.search(r"\b(?:phones?|under|cheapest)\b", lowered)
        ):
            return Interpretation("guide_question", search_text=bare)
        if re.search(r"\bwhy\b", lowered) and last_results:
            return Interpretation("explain", product_ids=list(last_results[:1]))
        it = re.search(
            r"\b(?:it|this|that|this phone|this one|the (?:first|second|third)(?: one)?)\b", lowered
        )
        if it and last_results and re.match(r"(?:does|is|has|how|what|can|will)\b", bare):
            position = re.search(r"\bthe (first|second|third)\b", lowered)
            place = ("first", "second", "third").index(position[1]) if position else 0
            topic = "" if vocabulary.phones_only else _topic(lowered)
            if (fields or topic) and place < len(last_results):
                return Interpretation(
                    "product_question",
                    product_ids=[last_results[place]],
                    fields=fields,
                    search_text=topic,
                )

    if RELAX.fullmatch(bare):
        return Interpretation("relax")

    result.cheaper = cheaper
    wanted = shelves.Wanted()
    if not vocabulary.phones_only:
        # Sorting first: "sort by battery" is not a request for batteries.
        _sort_rules(message)
        _stock_rule(message)
        _brand_rules(message, vocabulary)
        wanted = shelves.read(message, vocabulary.phone_models, current)
        if NOT_SOLD.search(lowered) and not (wanted.kinds or NOT_SOLD_BUT.search(lowered)):
            return Interpretation(
                "clarify",
                clarification="Specora has no clothing, shoes or jewellery. What else are you looking for?",
            )
    about_phones = "phones" in (wanted.categories or ([] if wanted.kinds else current))
    if vocabulary.phones_only or about_phones:
        _flag_rules(message)
        _spec_rules(message)
    _money_rules(message)
    _removal_rules(message)
    if vocabulary.phones_only:
        _brand_rules(message, vocabulary)
    _limit_rules(message)
    if vocabulary.phones_only or about_phones:
        _preference_rules(message)
    _apply_wanted(message, wanted)

    low, high = (result.set_constraints.get(k) for k in ("min_price", "max_price"))
    if low and high and low > high:
        result.clarification = "Your lowest price is above your highest price. Which should I use?"

    rest = message.text
    for pattern in PREFERENCES.values() if vocabulary.phones_only or about_phones else ():
        rest = re.sub(
            rf"\b(?:{pattern})\b",
            lambda m: m.group(0) if KEEP_FOR_SEARCH.search(m.group(0)) else " ",
            rest,
        )
    words = [w for w in re.findall(r"[a-z0-9][a-z0-9'.-]*", rest) if w.strip(".'-") not in FILLER]
    words = [w.strip(".'-") for w in words if len(w.strip(".'-")) > 1 or w.isdigit()]
    if products:
        names = dict(vocabulary.titles)
        words = [*(normalize_text(names[p]) for p in products), *words]
    result.search_text = " ".join(words)[:300]

    if reset:
        result.intent = "reset" if not result.changes_anything() else "search"
        if result.intent == "search":
            # "Start over, show me Aster phones": begin again, then apply the new request.
            result.fresh = True
            result.notes.append("I cleared your earlier requirements.")
    if result.clarification:
        result.intent = "clarify"
    elif not result.changes_anything() and result.intent != "reset":
        result.intent = "clarify"
        result.clarification = (
            (
                "What matters most to you? You could give a budget, a must-have such as NFC, or "
                "something you care about, such as battery."
            )
            if vocabulary.phones_only
            else "What are you looking for? Name a product, such as a desk lamp or a kettle, and "
            "anything it must have."
        )
    return result
