import httpx
import pytest
from sqlalchemy import select

from app.core.config import Settings
from app.models import Product, ProductDocument
from app.schemas.state import ShoppingState
from app.services.rag import assistant
from app.services.rag.assistant import respond
from app.services.rag.claims import Claim, answer_claims, comparison_claims, recommendation_claims
from app.services.rag.evidence import EvidenceSet, document_ids, find_guide
from app.services.rag.generation import compose
from app.services.rag.providers import OpenAICompatibleProvider, ProviderError
from app.services.rag.validation import problems


@pytest.fixture
def phones(db):
    return list(db.scalars(select(Product).order_by(Product.id).limit(3)).unique())


def facts(db, product, *keys):
    evidence = EvidenceSet()
    documents = document_ids(db, [product])
    return evidence, [evidence.fact(product, key, documents) for key in keys]


def test_evidence_points_at_the_stored_document_and_source_row(db, phones):
    _, (fact,) = facts(db, phones[0], "battery_mah")
    document = db.get(ProductDocument, fact.document_id)
    assert document.product_id == phones[0].id
    assert fact.value in document.content
    assert fact.source_record == f"{phones[0].external_product_id}, row {phones[0].source_row}"


def test_every_rule_based_claim_is_cited_and_supported(db):
    state = ShoppingState(
        constraints={"max_price": 60000, "min_ram_gb": 4, "supports_5g": True},
        preferences=["battery", "camera", "performance", "display", "lightweight"],
    )
    products = list(db.scalars(select(Product).order_by(Product.id)).unique())
    titles = [p.title for p in products]
    documents = document_ids(db, products)
    checked = 0
    for index, product in enumerate(products):
        evidence = EvidenceSet()
        others = [product, products[(index + 1) % len(products)]]
        claims = [
            *recommendation_claims(product, state, evidence, documents, ["slim"]),
            *comparison_claims(others, evidence, documents),
            *answer_claims(
                [product], ["supports_nfc", "water_resistance", "battery_mah"], evidence, documents
            ),
        ]
        for claim in claims:
            assert problems(claim, evidence.items, (), titles) == [], claim
            checked += 1
    assert checked > 500


def test_unlisted_values_are_reported_as_unlisted(db):
    product = db.scalars(
        select(Product).join(Product.spec).where(Product.spec.has(supports_nfc=None))
    ).first()
    evidence = EvidenceSet()
    claims = answer_claims([product], ["supports_nfc"], evidence, document_ids(db, [product]))
    assert claims[0].text == f"The catalogue does not list NFC for {product.title}."


def unsupported_claims(product, other):
    return [
        Claim(f"{product.title} costs ₹1.", ("E1",)),
        Claim(f"{product.title} costs {int(product.price)}.", ()),
        Claim(f"{product.title} costs {int(product.price)}.", ("E99",)),
        Claim(f"{other.title} is the better buy.", ("E1",)),
        Claim(f"{product.title} has a great camera.", ("E1", "E2")),
        Claim("The battery lasts two days.", ("E3",)),
        Claim("It is popular and has good reviews.", ("E1",)),
        Claim("It comes with a warranty.", ("E1",)),
        Claim("It is in stock.", ("E1",)),
        Claim(f"{product.title} supports 5G.", ("E4",)),  # the fixture's first phone is 4G
        Claim(f"{product.title} has NFC.", ("E1",)),
    ]


def test_unsupported_claims_are_rejected(db, phones):
    evidence, _ = facts(db, phones[0], "price", "main_camera_mp", "battery_mah", "supports_5g")
    titles = [p.title for p in phones]
    for claim in unsupported_claims(phones[0], phones[1]):
        assert problems(claim, evidence.items, (), titles), claim.text


def test_a_true_claim_written_by_a_model_is_accepted(db, phones):
    evidence, (price, _) = facts(db, phones[0], "price", "supports_5g")
    titles = [p.title for p in phones]
    assert (
        problems(
            Claim(f"{phones[0].title} costs {price.value}.", ("E1",)), evidence.items, (), titles
        )
        == []
    )
    assert (
        problems(Claim(f"{phones[0].title} does not have 5G.", ("E2",)), evidence.items, (), titles)
        == []
    )


class FakeProvider:
    name = "fake"

    def __init__(self, reply):
        self.reply = reply

    def complete_json(self, system, user):
        if isinstance(self.reply, Exception):
            raise self.reply
        return self.reply


def test_model_wording_is_used_only_when_fully_supported(db, phones):
    evidence, (price,) = facts(db, phones[0], "price")
    fallback = [Claim(f"Price: {price.value}.", ("E1",))]
    good = {"claims": [{"text": f"It costs {price.value}.", "evidence": ["E1"]}]}
    assert compose("q", fallback, evidence, FakeProvider(good)).generated_by == "fake"
    mixed = {"claims": [*good["claims"], {"text": "Battery life is superb.", "evidence": ["E1"]}]}
    answer = compose("q", fallback, evidence, FakeProvider(mixed))
    assert answer.generated_by == "rules" and answer.claims == fallback and answer.rejected == 1


@pytest.mark.parametrize(
    "reply", [ProviderError("down"), {}, {"claims": []}, {"claims": [1]}, {"claims": "x"}]
)
def test_provider_failure_uses_the_rule_based_answer(db, phones, reply):
    evidence, (price,) = facts(db, phones[0], "price")
    fallback = [Claim(f"Price: {price.value}.", ("E1",))]
    answer = compose("q", fallback, evidence, FakeProvider(reply))
    assert answer.claims == fallback and answer.generated_by == "rules"


def test_http_provider_contract():
    settings = Settings(
        generation_provider="openai_compatible",
        generation_base_url="https://llm.test/v1",
        generation_model="m",
        generation_api_key="secret",
    )
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"], seen["auth"] = str(request.url), request.headers["authorization"]
        return httpx.Response(200, json={"choices": [{"message": {"content": '{"ok": 1}'}}]})

    provider = OpenAICompatibleProvider(settings, httpx.MockTransport(handler))
    assert provider.complete_json("s", "u") == {"ok": 1}
    assert seen == {"url": "https://llm.test/v1/chat/completions", "auth": "Bearer secret"}
    for response in (
        httpx.Response(500),
        httpx.Response(200, text="hi"),
        httpx.Response(200, json={"choices": []}),
    ):
        failing = OpenAICompatibleProvider(settings, httpx.MockTransport(lambda _, r=response: r))
        with pytest.raises(ProviderError):
            failing.complete_json("s", "u")


def test_guides_are_retrieved_by_term_and_by_meaning(db, settings):
    assert find_guide(db, settings, "what does ip68 mean").meta["title"].startswith("IP")
    assert "NFC" in find_guide(db, settings, "what is near field communication").content
    guide = find_guide(db, settings, "explain how many times the screen redraws each second")
    assert guide.meta["title"] == "Display refresh rate"


def test_assistant_conversation_keeps_identity_and_state(db, settings):
    state = ShoppingState()
    for message in ("phones under 30000 with 5G", "prioritise battery"):
        reply = respond(db, settings, message, state)
        state = reply.state
    assert state.constraints.active() == {"max_price": 30000, "supports_5g": True}
    cited = {e.product_id for e in reply.evidence.items}
    assert cited <= {p.external_product_id for p in reply.products}
    reply = respond(db, settings, "compare the first two", state)
    assert reply.intent == "compare" and reply.compare_ids == state.last_results[:2]
    assert reply.answer.claims


def test_assistant_admits_when_nothing_matches(db, settings):
    reply = respond(db, settings, "phones under 1000 rupees", ShoppingState())
    assert reply.products == [] and reply.answer.claims == []
    assert "No phone meets" in reply.lead
    reply = respond(db, settings, "only Samsung", ShoppingState())
    assert reply.lead.startswith("This catalogue has no Samsung phones.")


def test_model_cannot_change_which_phones_are_returned(db, settings, monkeypatch):
    plain = respond(db, settings, "phones under 20000", ShoppingState())
    lying = FakeProvider({"claims": [{"text": "Buy the Cedar Max 5G.", "evidence": ["E1"]}]})
    monkeypatch.setattr(assistant, "get_generation_provider", lambda _: lying)
    reply = respond(db, settings, "phones under 20000", ShoppingState())
    assert reply.products == plain.products
    assert reply.answer.text == plain.answer.text


def test_the_shoppers_conversation_from_the_brief(db, settings):
    """Budget and RAM, then a brand, then the batteries, then cheaper phones."""
    wanted = {"max_price": 30000, "min_ram_gb": 8}
    first = respond(db, settings, "I need a phone under ₹30,000 with 8GB RAM.", ShoppingState())
    assert first.products and first.state.constraints.active() == wanted
    wanted["brands_include"] = ["Cedar"]
    brand = respond(db, settings, "Only Cedar.", first.state)
    assert brand.state.constraints.active() == wanted
    assert {p.brand for p in brand.products} == {"Cedar"}
    battery = respond(db, settings, "Which one has the better battery?", brand.state)
    assert battery.intent == "compare" and battery.compare_ids == brand.state.last_results
    assert {e.field for e in battery.evidence.items} == {"battery_mah"}
    cheaper = respond(db, settings, "Show me cheaper alternatives.", battery.state)
    assert cheaper.state.constraints.active() == wanted
    prices = [p.price for p in cheaper.products]
    assert prices == sorted(prices)


def test_alternatives_to_a_phone_keep_requirements_and_leave_it_out(db, settings):
    state = ShoppingState(constraints={"min_ram_gb": 8})
    reply = respond(db, settings, "something cheaper than the Alder Pro 4G", state)
    assert reply.intent == "similar" and reply.products
    original = next(p for p in db.query(Product) if p.title == "Alder Pro 4G")
    for found in reply.products:
        assert found.price < original.price and found.spec.ram_gb >= 8
        assert found.availability == "in_stock"
    assert reply.state.constraints == state.constraints


def test_a_failed_model_is_reported_and_asked_once(db, settings, monkeypatch):
    class Down:
        name, calls = "down", 0

        def complete_json(self, system, user):
            self.calls += 1
            raise ProviderError("timeout")

    down = Down()
    plain = respond(db, settings, "something zippy under 20000", ShoppingState())
    monkeypatch.setattr(assistant, "get_generation_provider", lambda _: down)
    reply = respond(db, settings, "something zippy under 20000", ShoppingState())
    assert down.calls == 1
    assert reply.notes[-1] == assistant.MODEL_UNAVAILABLE
    assert (reply.products, reply.answer.text) == (plain.products, plain.answer.text)
