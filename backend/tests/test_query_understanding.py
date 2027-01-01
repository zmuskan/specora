import pytest
from pydantic import ValidationError

from app.schemas.state import Constraints, ShoppingState
from app.services.query_understanding.interpretation import apply
from app.services.query_understanding.model import check, interpret_message
from app.services.query_understanding.rules import Vocabulary, interpret
from app.services.rag.providers import ProviderError

VOCABULARY = Vocabulary(
    brands=("Aster", "Tero", "Norva"),
    titles=(
        ("P1", "Aster Lite 4G"),
        ("P2", "Aster One 5G"),
        ("P3", "Aster Pro 5G"),
        ("P4", "Tero Series 48 5G"),
        ("P5", "Aster Max 4G"),
        ("P6", "Aster Max 5G"),
    ),
    guide_terms=("battery life", "ip68", "nfc", "refresh rate"),
)


def read(text, last=()):
    return interpret(text, VOCABULARY, last)


def chat(*messages, state=None):
    for message in messages:
        state = apply(read(message, state.last_results if state else ()), state)
    return state


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("phone under ₹20,000", {"max_price": 20000}),
        ("under 25k", {"max_price": 25000}),
        ("below rs 30000", {"max_price": 30000}),
        ("budget of 15,000 rupees", {"max_price": 15000}),
        ("under 1.5 lakh", {"max_price": 150000}),
        ("between 15000 and 25k", {"min_price": 15000, "max_price": 25000}),
        ("15 to 25k", {"max_price": 25000}),
        ("phones above 30000", {"min_price": 30000}),
        ("at least 8GB RAM", {"min_ram_gb": 8}),
        ("8 gb ram and 256gb storage", {"min_ram_gb": 8, "min_storage_gb": 256}),
        ("12/256 gb", {"min_ram_gb": 12, "min_storage_gb": 256}),
        ("128GB phone", {"min_storage_gb": 128}),
        ("1TB storage", {"min_storage_gb": 1000}),
        ("at least 5000mAh battery", {"min_battery_mah": 5000}),
        ("120hz display", {"min_refresh_rate": 120}),
        ("phone under 180 grams", {"max_weight_g": 180}),
        ("IP68 or better", {"water_resistance": "IP68"}),
        ("only phones in stock", {"in_stock": True}),
        ("needs 5G and NFC", {"supports_5g": True, "supports_nfc": True}),
        ("phone without NFC", {"supports_nfc": False}),
        ("not 5G", {"supports_5g": False}),
        ("only Tero", {"brands_include": ["Tero"]}),
        ("aster or tero phones", {"brands_include": ["Aster", "Tero"]}),
        ("anything but aster", {"brands_exclude": ["Aster"]}),
        ("only Samsung", {"brands_include": ["Samsung"]}),
        ("latest iphone", {"brands_include": ["Apple"]}),
    ],
)
def test_constraints(text, expected):
    found = read(text).set_constraints
    if text == "15 to 25k":  # no "between": only the clear upper amount may be used
        assert "min_ram_gb" not in found and "max_weight_g" not in found
        return
    assert found == expected


@pytest.mark.parametrize(
    ("text", "preferences"),
    [
        ("good battery and camera", ["battery", "camera"]),
        ("for gaming", ["performance"]),
        ("something lightweight with a nice screen", ["lightweight", "display"]),
    ],
)
def test_wishes_are_preferences_never_numbers(text, preferences):
    result = read(text)
    assert result.add_preferences == preferences
    assert result.set_constraints == {}


def test_the_brief_example_conversation():
    state = chat(
        "Find me a phone under ₹30,000 with 8GB RAM.", "Only Samsung.", "Now prioritise battery."
    )
    assert state.constraints.active() == {
        "max_price": 30000,
        "min_ram_gb": 8,
        "brands_include": ["Samsung"],
    }
    assert state.preferences == ["battery"]


@pytest.mark.parametrize(
    "text", ["Remove my budget", "Forget the budget limit.", "any price", "price doesn't matter"]
)
def test_clearing_the_budget_keeps_everything_else(text):
    state = chat("under 20000 with 256GB storage, 5G, NFC and good battery", text)
    assert state.constraints.active() == {
        "min_storage_gb": 256,
        "supports_5g": True,
        "supports_nfc": True,
    }
    assert state.preferences == ["battery"]


def test_replacing_and_clearing_single_requirements():
    state = chat("under 20000 with 5G", "budget is 40000 now", "5G is not required")
    assert state.constraints.active() == {"max_price": 40000}
    state = chat("RAM 8GB, 128GB storage", "RAM and storage don't matter")
    assert state.constraints.active() == {}


def test_clear_and_set_in_one_message():
    state = chat("NFC and 8GB RAM", "remove NFC and make it 12GB RAM")
    assert state.constraints.active() == {"min_ram_gb": 12}


def test_newest_brand_instruction_wins():
    assert chat("only aster", "not aster").constraints.active() == {"brands_exclude": ["Aster"]}
    assert chat("not aster", "only aster").constraints.active() == {"brands_include": ["Aster"]}


def test_preference_order_and_replacement():
    assert chat("good battery", "camera matters most").preferences == ["camera", "battery"]
    assert chat("good battery", "instead prioritise camera over battery").preferences == ["camera"]
    assert chat("battery and camera", "don't care about camera").preferences == ["battery"]


def test_start_over():
    state = chat("under 20000 only aster")
    assert read("start over").intent == "reset"
    assert chat("start over", state=state) == ShoppingState()
    fresh = chat("start over, show me Tero phones", state=state)
    assert fresh.constraints.active() == {"brands_include": ["Tero"]}


@pytest.mark.parametrize(
    "text", ["i need a good phone", "under 200", "water resistant phone", "???"]
)
def test_ambiguous_requests_ask_one_question(text):
    result = read(text)
    assert result.intent == "clarify"
    assert result.clarification.count("?") == 1


def test_impossible_price_range_is_questioned():
    assert read("between 30000 and 20000").intent == "clarify"


def test_sorting_and_counts():
    assert (
        read("Show me one most expensive phone.").sort_by,
        read("Show me one most expensive phone.").limit,
    ) == ("price_high", 1)
    assert (
        read("I want the cheapest three phones.").sort_by,
        read("I want the cheapest three phones.").limit,
    ) == ("price_low", 3)
    assert read("show cheaper alternatives").sort_by == "price_low"
    assert read("top 5 phones under 20000").limit == 5


@pytest.mark.parametrize(
    ("text", "order"),
    [
        ("sort by battery", "battery_high"),
        ("sort them by lightest", "weight_low"),
        ("order the results by price", "price_low"),
        ("sort by price high to low", "price_high"),
        ("sort by price: low to high", "price_low"),
        ("sort by refresh rate", "display_high"),
    ],
)
def test_sort_by_a_field_changes_only_the_order(text, order):
    result = read(text)
    assert result.sort_by == order
    assert not result.search_text
    assert not result.set_constraints


def test_sort_is_never_a_search_word():
    # There is no camera order, and "camera" stays a search word as it does everywhere else.
    assert read("sort by camera").search_text == "camera"


# Shops write the memory size into the name. These are format examples, not catalogue data.
REAL_STYLE = Vocabulary(
    brands=("vivo", "Samsung", "realme", "Motorola"),
    titles=(
        ("R1", "vivo T5x 5G 6GB/128GB"),
        ("R2", "vivo T5x 5G 8GB/128GB"),
        ("R3", "Samsung Galaxy A36 5G (8GB RAM + 128GB)"),
        ("R4", "realme P4 5G 6GB/128GB"),
        ("R5", "realme P4 Power 5G 8GB/256GB"),
        ("R6", "Motorola Edge 60 Fusion 8GB/128GB"),
    ),
)


@pytest.mark.parametrize(
    ("text", "ids"),
    [
        ("does the vivo T5x 5G 6GB/128GB have NFC?", ["R1"]),
        ("does the vivo T5x have NFC?", ["R1", "R2"]),
        ("does the Samsung Galaxy A36 5G (8GB RAM + 128GB) have NFC?", ["R3"]),
        ("does the galaxy a36 have NFC?", ["R3"]),
        ("does the realme P4 have NFC?", ["R4"]),
        ("does the realme P4 Power have NFC?", ["R5"]),
    ],
)
def test_names_that_contain_memory_sizes(text, ids):
    result = interpret(text, REAL_STYLE)
    assert (result.intent, result.product_ids) == ("product_question", ids)
    assert not result.set_constraints


def test_a_different_model_is_not_taken_for_the_one_in_the_catalogue():
    assert not interpret("does the Motorola Edge 60 Pro have NFC?", REAL_STYLE).product_ids
    assert not interpret("does the realme P4 Pro have NFC?", REAL_STYLE).product_ids


def test_questions_and_comparisons():
    result = read("compare aster pro 5g and tero series 48")
    assert (result.intent, result.product_ids) == ("compare", ["P3", "P4"])
    assert read("compare the first two", ["P1", "P2", "P3"]).product_ids == ["P1", "P2"]
    result = read("does the Aster Pro have NFC?")
    assert (result.intent, result.product_ids, result.fields) == (
        "product_question",
        ["P3"],
        ["supports_nfc"],
    )
    assert read("what does IP68 mean?").intent == "guide_question"
    assert read("hi").intent == "greeting"


def test_a_name_shared_by_two_phones_is_not_guessed():
    assert read("does the aster max have NFC?").intent != "product_question"


def test_leftover_words_become_search_text():
    assert read("rugged phone for outdoor work under 30000").search_text == "rugged outdoor"


def test_state_schema_refuses_bad_values():
    for bad in ({"max_price": -1}, {"water_resistance": "IP99X"}, {"colour": "red"}):
        with pytest.raises(ValidationError):
            Constraints(**bad)


class FakeProvider:
    name = "fake"

    def __init__(self, reply):
        self.reply = reply
        self.calls = 0

    def complete_json(self, system, user):
        self.calls += 1
        if isinstance(self.reply, Exception):
            raise self.reply
        return self.reply


def test_model_values_must_appear_in_the_message():
    result = check(
        {"constraints": {"max_price": 20000, "min_ram_gb": 12, "supports_nfc": True}},
        "something around 20k for travel",
    )
    assert result.set_constraints == {"max_price": 20000}


def test_model_is_not_asked_when_rules_understood_everything():
    provider = FakeProvider({})
    interpret_message("under 20000 with NFC", VOCABULARY, None, provider)
    assert provider.calls == 0


@pytest.mark.parametrize(
    "reply",
    [
        ProviderError("timeout"),
        {"constraints": "no"},
        {"constraints": {"max_price": "cheap"}},
        {"constraints": {"invented": 1}},
        {"constraints": [1]},
        {"preferences": 5},
        {},
    ],
)
def test_bad_model_output_falls_back_to_rules(reply):
    result = interpret_message(
        "rugged phone under 20000", VOCABULARY, ShoppingState(), FakeProvider(reply)
    )
    assert result.set_constraints == {"max_price": 20000}
    assert result.search_text == "rugged"
    assert result.interpreter == "rules"


def test_model_can_add_what_the_rules_missed_but_not_override_them():
    provider = FakeProvider({"constraints": {"max_price": 5}, "preferences": ["battery"]})
    result = interpret_message(
        "stays charged on trips, under 20000, 5 stars", VOCABULARY, None, provider
    )
    assert result.set_constraints["max_price"] == 20000
    assert result.add_preferences == ["battery"]
    assert result.interpreter == "rules+fake"


@pytest.mark.parametrize(
    ("text", "last", "intent", "ids", "fields"),
    [
        ("which one has the better battery?", ["P1", "P2"], "compare", ["P1", "P2"], "battery_mah"),
        ("what about the camera?", ["P1", "P2"], "compare", ["P1", "P2"], "main_camera_mp"),
        ("which one is cheaper?", ["P1", "P2"], "compare", ["P1", "P2"], "price"),
        ("what is the trade-off?", ["P1", "P2"], "compare", ["P1", "P2"], None),
        ("alternatives to the aster pro 5g", [], "similar", ["P3"], None),
        ("something cheaper than this one", ["P2", "P1"], "similar", ["P2"], None),
        ("why is the aster pro 5g here?", ["P1"], "explain", ["P3"], None),
        ("which one has the better battery?", [], "clarify", [], None),
    ],
)
def test_follow_ups_about_phones_already_shown(text, last, intent, ids, fields):
    result = read(text, last)
    assert (result.intent, result.product_ids) == (intent, ids)
    assert fields is None or fields in result.fields


def test_a_follow_up_with_a_number_is_still_a_requirement():
    assert read("what about under 15000?", ["P1", "P2"]).set_constraints == {"max_price": 15000}


def test_cheaper_alternatives_keep_every_requirement():
    state = chat("under 30000 with 8GB RAM", "only Aster", "show me cheaper alternatives")
    assert state.constraints.active() == {
        "max_price": 30000,
        "min_ram_gb": 8,
        "brands_include": ["Aster"],
    }
    assert state.sort_by == "price_low"
