import pytest
from sqlalchemy import func, select

from app.models import Product, ProductDocument, ProductEmbedding
from app.services.ingestion.catalogue_file import (
    CatalogueError,
    parse_ip,
    parse_number,
    read_catalogue,
)
from app.services.ingestion.documents import split_description
from app.services.ingestion.pipeline import build_documents, build_embeddings, import_catalogue
from app.services.retrieval.embeddings import get_embedding_provider
from tests.fixture_catalogue import HEADER, clean_rows, dirty_rows, write


@pytest.fixture
def parsed(tmp_path):
    return read_catalogue(write(tmp_path / "dirty.xlsx", clean_rows() + dirty_rows()))


def row(parsed, identifier):
    return next(r for r in parsed.rows if r["external_product_id"] == identifier)


def problem_fields(parsed):
    return {p["field"] for p in parsed.report["value_problems"]}


@pytest.mark.parametrize(
    ("value", "expected"),
    [(14999, 14999), ("₹14,999", 14999), ("5000 mAh", 5000), ("1 TB", 1024), (" 8 GB ", 8)],
)
def test_numbers_are_normalised(value, expected):
    assert parse_number(value) == expected


@pytest.mark.parametrize("value", ["call us", "5000-6000", "about 5", "1e5x"])
def test_unreadable_numbers_are_refused(value):
    with pytest.raises(ValueError):
        parse_number(value)


def test_ip_ratings_keep_unknown_digits():
    assert parse_ip("ip 68") == ("IP68", 6, 8)
    assert parse_ip("IPX8") == ("IPX8", None, 8)
    with pytest.raises(ValueError):
        parse_ip("splash")


def test_finds_product_sheet_and_reports_counts(parsed):
    assert parsed.sheet == "Products"
    assert parsed.report["rows_read"] == 67
    assert parsed.report["rows_accepted"] == 64
    assert parsed.report["rows_rejected"] == 3


def test_duplicates_and_missing_ids_are_rejected_with_reasons(parsed):
    reasons = [r["reason"] for r in parsed.report["rejected"]]
    assert reasons == [
        "exact duplicate of product ID FX001",
        "conflicting duplicate of product ID FX001",
        "missing external_product_id",
    ]


def test_invalid_prices_become_unknown_not_zero(parsed):
    assert row(parsed, "FX901")["price"] is None
    assert row(parsed, "FX902")["price"] is None
    assert "price" in problem_fields(parsed)


def test_invalid_flags_become_unknown_not_false(parsed):
    odd = row(parsed, "FX903")
    assert odd["supports_nfc"] is None
    assert odd["water_resistance"] is None
    assert odd["availability"] == "unknown"
    assert {"supports_nfc", "water_resistance", "availability"} <= problem_fields(parsed)


def test_units_in_cells_are_read(parsed):
    assert (row(parsed, "FX904")["price"], row(parsed, "FX904")["battery_mah"]) == (12499, 5000)


def test_reading_twice_gives_the_same_result(tmp_path, parsed):
    again = read_catalogue(tmp_path / "dirty.xlsx")
    assert (again.rows, again.report) == (parsed.rows, parsed.report)


def test_missing_file_and_missing_columns_are_explained(tmp_path):
    with pytest.raises(CatalogueError, match="not found"):
        read_catalogue(tmp_path / "none.xlsx")
    import pandas as pd

    pd.DataFrame({"Name": ["x"]}).to_excel(tmp_path / "wrong.xlsx", index=False)
    with pytest.raises(CatalogueError, match="required columns"):
        read_catalogue(tmp_path / "wrong.xlsx")
    (tmp_path / "broken.xlsx").write_text("not a workbook")
    with pytest.raises(CatalogueError, match="not a readable"):
        read_catalogue(tmp_path / "broken.xlsx")


def test_import_is_idempotent(db, tmp_path):
    same = read_catalogue(write(tmp_path / "same.xlsx", clean_rows()))
    assert import_catalogue(db, same, "demonstration") == {
        "created": 0,
        "updated": 0,
        "unchanged": 60,
        "deactivated": 0,
    }
    assert build_documents(db)["unchanged"] == db.scalar(
        select(func.count()).select_from(ProductDocument)
    )
    assert build_embeddings(db, get_embedding_provider())["embedded"] == 0


def test_a_changed_row_updates_only_its_own_documents_and_embeddings(db, tmp_path):
    rows = clean_rows()
    rows[0][HEADER.index("Price (INR)")] = 12345
    del rows[-1]
    changes = import_catalogue(
        db, read_catalogue(write(tmp_path / "new.xlsx", rows)), "demonstration"
    )
    assert changes == {"created": 0, "updated": 1, "unchanged": 58, "deactivated": 1}
    documents = build_documents(db)
    assert (documents["updated"], documents["deleted"]) == (1, 2)
    assert build_embeddings(db, get_embedding_provider())["embedded"] == 1
    gone = db.scalar(select(Product).where(Product.external_product_id == "FX060"))
    assert gone is not None and not gone.is_active


def test_embeddings_record_their_model(db):
    provider = get_embedding_provider()
    kinds = db.execute(
        select(
            ProductEmbedding.embedding_model,
            ProductEmbedding.embedding_version,
            ProductEmbedding.dimension,
        ).distinct()
    ).all()
    assert kinds == [(provider.model, provider.version, 384)]


def test_documents_leave_out_unknown_values(db):
    product = db.scalars(
        select(Product)
        .join(Product.spec)
        .where(Product.spec.property.mapper.class_.supports_nfc.is_(None))
    ).first()
    document = db.scalar(
        select(ProductDocument).where(
            ProductDocument.product_id == product.id,
            ProductDocument.document_type == "specifications",
        )
    )
    assert "NFC" not in document.content
    assert product.title in document.content


def test_long_descriptions_split_on_sentences_only():
    text = " ".join(f"Sentence number {i} has exactly seven words." for i in range(40))
    chunks = split_description(text, limit=50)
    assert len(chunks) > 1
    assert all(c.endswith(".") and len(c.split()) <= 50 for c in chunks)
    assert " ".join(chunks) == text
