import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from app.core.config import Settings, get_settings
from app.core.ratelimit import RateLimiter
from app.db.session import get_db
from app.main import create_app


def in_stock(client, count=2):
    items = client.get("/api/products", params={"in_stock": True}).json()["items"]
    return [p["id"] for p in items[:count]]


def test_health_reports_what_is_loaded(client):
    body = client.get("/api/health").json()
    assert body["status"] == "ok"
    expected = {
        "source": "demonstration",
        "is_demonstration": True,
        "products": 60,
        "categories": 1,
    }
    assert expected.items() <= body["catalogue"].items()
    assert body["dense_retrieval"] is True and body["generation_provider"] is False


def test_product_list_pages_do_not_overlap(client):
    pages = [
        client.get("/api/products", params={"page": n, "page_size": 25}).json()
        for n in (1, 2, 3, 4)
    ]
    ids = [p["id"] for page in pages for p in page["items"]]
    assert [len(p["items"]) for p in pages] == [25, 25, 10, 0]
    assert len(set(ids)) == pages[0]["total"] == 60


def test_product_detail(client):
    body = client.get("/api/products/FX005").json()
    assert body["id"] == "FX005" and body["source_record"] == "FX005, row 6"
    values = {s["key"]: s["value"] for s in body["specifications"]}
    assert values["operating_system"] == "Not listed"
    assert all(r["id"] != "FX005" for r in body["related"])


@pytest.mark.parametrize("path", ["/api/products/NOPE", "/api/nothing"])
def test_not_found(client, path):
    response = client.get(path)
    assert response.status_code == 404 and response.json()["request_id"]


@pytest.mark.parametrize(
    "params",
    [
        {"page": 0},
        {"page_size": 500},
        {"max_price": -5},
        {"q": "x" * 501},
        {"colour": "red"},
        {"water_resistance": "IP68' OR 1=1"},
        {"sort_by": "price; DROP TABLE products"},
    ],
)
def test_invalid_search_requests(client, params):
    assert client.get("/api/search", params=params).status_code == 422


def test_search_combines_sentence_and_manual_filters(client):
    body = client.get(
        "/api/search",
        params={
            "q": "5G phone under 40000",
            "max_price": 30000,
            "brands_include": ["Cedar", "Maple"],
            "page_size": 48,
        },
    ).json()
    active = body["state"]["constraints"]
    assert (active["max_price"], active["supports_5g"]) == (30000, True)
    assert body["items"]
    for item in body["items"]:
        assert item["product"]["price"] <= 30000
        assert item["product"]["brand"] in ("Cedar", "Maple")
        assert item["answer"]["claims"] and item["answer"]["evidence"]


def test_search_without_interpretation_uses_the_words_as_given(client):
    body = client.get("/api/search", params={"q": "gaming", "interpret": False}).json()
    assert body["state"]["search_text"] == "gaming"
    assert body["state"]["preferences"] == []
    assert body["retrieval_mode"] == "hybrid"


def test_search_empty_and_unclear(client):
    body = client.get("/api/search", params={"q": "under 1000 rupees"}).json()
    assert (body["status"], body["total"]) == ("no_results", 0)
    body = client.get("/api/search", params={"q": "a good phone"}).json()
    assert body["status"] == "clarification" and body["clarification"]
    assert client.get("/api/search").json()["total"] == 60


def test_sql_in_a_query_is_only_text(client):
    response = client.get("/api/search", params={"q": "'; DROP TABLE products; --"})
    assert response.status_code == 200
    assert client.get("/api/products").json()["total"] == 60


def test_post_search_and_recommendations(client):
    first = client.post("/api/search/query", json={"query": "under 30000"}).json()
    second = client.post(
        "/api/search/query", json={"query": "with NFC", "state": first["state"]}
    ).json()
    assert second["state"]["constraints"]["max_price"] == 30000
    assert second["state"]["constraints"]["supports_nfc"] is True
    body = client.post("/api/recommendations", json={"query": "good battery", "limit": 3}).json()
    assert len(body["items"]) == 3


def test_chat_remembers_the_conversation(client):
    client.post("/api/chat", json={"message": "phones under 30000"})
    body = client.post("/api/chat", json={"message": "only cedar"}).json()
    assert body["state"]["constraints"]["max_price"] == 30000
    assert all(p["brand"] == "Cedar" for p in body["products"])
    ids = {e["id"] for e in body["reply"]["evidence"]}
    assert all(set(c["evidence"]) <= ids for c in body["reply"]["claims"])
    assert client.post("/api/chat", json={"message": "  "}).status_code == 422


def test_compare(client):
    body = client.post("/api/compare", json={"product_ids": ["FX001", "FX002", "FX003"]}).json()
    assert [p["id"] for p in body["products"]] == ["FX001", "FX002", "FX003"]
    assert all(len(row["values"]) == 3 for row in body["rows"])
    assert body["summary"]["claims"]
    for ids, status in (
        (["FX001"], 422),
        (["FX001", "FX001"], 422),
        (["FX001", "NOPE"], 404),
        (["FX001", "FX002", "FX003", "FX004"], 422),
    ):
        assert client.post("/api/compare", json={"product_ids": ids}).status_code == status


def test_categories_count_what_a_search_returns(client):
    for category in client.get("/api/categories").json():
        found = client.get("/api/search", params={"categories": category["key"]}).json()
        assert found["total"] == category["count"] > 0
        for kind in category["kinds"]:
            assert (
                client.get("/api/search", params={"kinds": kind["key"]}).json()["total"]
                == kind["count"]
            )
    options = client.get("/api/filters").json()
    assert sum(b["count"] for b in options["brands"]) == options["total"] == 60


def test_cart_life_cycle(client):
    first, second = in_stock(client)
    assert client.get("/api/cart").json()["items"] == []
    assert "set-cookie" not in client.get("/api/cart").headers
    response = client.post("/api/cart/items", json={"product_id": first, "quantity": 2})
    assert response.status_code == 201
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie
    client.post("/api/cart/items", json={"product_id": first})
    cart = client.post("/api/cart/items", json={"product_id": second}).json()
    assert [i["quantity"] for i in cart["items"]] == [3, 1]
    assert cart["subtotal"] == sum(i["product"]["price"] * i["quantity"] for i in cart["items"])
    item = cart["items"][0]["id"]
    assert (
        client.patch(f"/api/cart/items/{item}", json={"quantity": 1}).json()["items"][0]["quantity"]
        == 1
    )
    assert len(client.delete(f"/api/cart/items/{item}").json()["items"]) == 1
    assert client.delete(f"/api/cart/items/{item}").status_code == 404


def test_cart_rejects_bad_products_and_quantities(client):
    first = in_stock(client, 1)[0]
    everything = [
        p
        for n in (1, 2)
        for p in client.get("/api/products", params={"page": n, "page_size": 48}).json()["items"]
    ]
    sold_out = next(p["id"] for p in everything if p["availability"] == "out_of_stock")
    for body, status in (
        ({"product_id": "NOPE"}, 404),
        ({"product_id": sold_out}, 409),
        ({"product_id": first, "quantity": 0}, 422),
        ({"product_id": first, "quantity": 11}, 422),
        ({"product_id": first, "price": 1}, 422),
    ):
        assert client.post("/api/cart/items", json=body).status_code == status
    client.post("/api/cart/items", json={"product_id": first, "quantity": 10})
    response = client.post("/api/cart/items", json={"product_id": first})
    assert (response.status_code, response.json()["error"]) == (409, "quantity_limit")


def test_one_shopper_cannot_change_another_cart(client):
    first = in_stock(client, 1)[0]
    item = client.post("/api/cart/items", json={"product_id": first}).json()["items"][0]["id"]
    with TestClient(create_app()) as stranger:
        stranger.post("/api/cart/items", json={"product_id": first})
        assert stranger.delete(f"/api/cart/items/{item}").status_code == 404
        assert stranger.patch(f"/api/cart/items/{item}", json={"quantity": 5}).status_code == 404
    assert client.get("/api/cart").json()["items"][0]["quantity"] == 1


def test_checkout_is_only_a_preview(client):
    assert client.post("/api/checkout/preview").status_code == 409
    client.post("/api/cart/items", json={"product_id": in_stock(client, 1)[0]})
    body = client.post("/api/checkout/preview").json()
    assert body["is_preview"] is True and "No order is placed" in body["notice"]
    assert not any("order_id" in key for key in body)
    assert client.get("/api/cart").json()["items"]


def test_database_failure_is_a_clean_503():
    app = create_app()

    def broken():
        raise OperationalError("SELECT secret", {}, Exception("password=hunter2"))

    app.dependency_overrides[get_db] = broken
    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.get("/api/products")
    assert response.status_code == 503
    assert "secret" not in response.text and "hunter2" not in response.text


def test_rate_limit(client):
    limiter = RateLimiter(2)
    assert limiter.retry_after("a", 0) is None and limiter.retry_after("a", 1) is None
    assert limiter.retry_after("a", 2) == 58
    assert limiter.retry_after("b", 2) is None and limiter.retry_after("a", 61) is None
    app = create_app()
    app.dependency_overrides[get_settings] = lambda: Settings(rate_limit_per_minute=1)
    with TestClient(app) as limited:
        assert limited.get("/api/search").status_code == 200
        response = limited.get("/api/search")
        assert response.status_code == 429 and int(response.headers["retry-after"]) > 0
        assert limited.get("/api/products").status_code == 200


def test_oversized_body_is_refused(client):
    assert client.post("/api/chat", content=b"x" * 70_000).status_code == 413


def test_production_settings_are_strict():
    with pytest.raises(ValueError, match="CORS_ORIGINS"):
        Settings(app_env="production", cors_origins="*", database_url="postgres://x/y")
    assert Settings(database_url="postgres://x/y").database_url.startswith("postgresql+psycopg://")


def test_no_ollama_anywhere_in_the_backend():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    for folder in ("app", "scripts", "migrations"):
        for path in (root / folder).rglob("*.py"):
            text = path.read_text().lower()
            assert "ollama" not in text and "11434" not in text, path


def test_product_standing_matches_the_catalogue(client, db):
    from sqlalchemy import select

    from app.models import Product

    products = db.scalars(select(Product).where(Product.is_active)).unique().all()
    checked = 0
    for product in products:
        body = client.get(f"/api/products/{product.external_product_id}").json()
        others = [p for p in products if p.id != product.id]
        lighter = sum(p.spec.weight_g > product.spec.weight_g for p in others)
        said = [s for s in body["strengths"] if s.startswith("Lighter than")]
        assert bool(said) == (lighter >= 0.6 * len(others))
        if said:
            checked += 1
            assert said == [f"Lighter than {lighter} of {len(others)} other phones here"]
        missing = [s for s in body["considerations"] if s.startswith("Not listed")]
        assert ("NFC" in "".join(missing)) == (product.spec.supports_nfc is None)
    assert checked
