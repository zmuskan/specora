"""Idempotent import: upsert products, rebuild changed documents, embed only what changed."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import delete, select, text
from sqlalchemy.orm import Session

from app.models import (
    CatalogueImport,
    Product,
    ProductDocument,
    ProductEmbedding,
    ProductSourceRecord,
    ProductSpecification,
)
from app.services.ingestion.abo import ParsedAbo
from app.services.ingestion.catalogue_file import ParsedCatalogue
from app.services.ingestion.documents import Document, guide_documents, product_documents
from app.services.retrieval.embeddings import EmbeddingProvider

PRODUCT_FIELDS = (
    "brand",
    "model_name",
    "title",
    "description",
    "price",
    "availability",
    "image_url",
    "source_row",
)
SPEC_FIELDS = tuple(c.key for c in ProductSpecification.__table__.columns if c.key != "product_id")
IMPORT_LOCK = 7_310_001


def _assign(target: Any, values: dict[str, Any], names: tuple[str, ...]) -> bool:
    changed = False
    for name in names:
        new, old = values.get(name), getattr(target, name)
        if name == "price" and old is not None:
            old = float(old)
        if new != old:
            setattr(target, name, new)
            changed = True
    return changed


def import_catalogue(db: Session, parsed: ParsedCatalogue, source: str) -> dict[str, Any]:
    """Make this source's products match the file. Runs in the caller's transaction.

    A product that is no longer in the file is deactivated, not deleted, so carts keep working.
    """
    db.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": IMPORT_LOCK})
    existing = {
        p.external_product_id: p
        for p in db.scalars(select(Product).where(Product.category == "phones")).unique()
    }
    counts = {"created": 0, "updated": 0, "unchanged": 0, "deactivated": 0}

    for row in parsed.rows:
        identifier = row["external_product_id"]
        product = existing.pop(identifier, None)
        if product is None:
            product = Product(external_product_id=identifier, source=source, currency="INR")
            product.spec = ProductSpecification(additional_attributes={})
            product.is_active = True
            _assign(product, row, PRODUCT_FIELDS)
            _assign(product.spec, row, SPEC_FIELDS)
            db.add(product)
            counts["created"] += 1
            continue
        changed = _assign(product, row, PRODUCT_FIELDS)
        changed = _assign(product.spec, row, SPEC_FIELDS) or changed
        if product.source != source or not product.is_active:
            product.source, product.is_active, changed = source, True, True
        if changed:
            product.updated_at = datetime.now(UTC)
        counts["updated" if changed else "unchanged"] += 1

    for product in existing.values():
        if product.is_active:
            product.is_active = False
            product.updated_at = datetime.now(UTC)
            counts["deactivated"] += 1

    db.flush()
    db.add(
        CatalogueImport(
            source=source,
            file_name=parsed.file_name,
            file_sha256=parsed.file_sha256,
            report={**parsed.report, "changes": counts},
        )
    )
    db.flush()
    return counts


RECORD_FIELDS = (
    "brand",
    "model_name",
    "title",
    "description",
    "category",
    "kind",
    "price",
    "availability",
    "image_url",
    "images",
    "attributes",
    "attribute_sources",
    "family",
    "source_url",
)


def import_records(db: Session, parsed: ParsedAbo) -> dict[str, Any]:
    """Make one dataset's products match what its adapter read. Other sources are untouched."""
    db.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": IMPORT_LOCK})
    existing = {
        p.external_product_id: p
        for p in db.scalars(select(Product).where(Product.source == parsed.source)).unique()
    }
    records = {
        r.product_id: r
        for r in db.scalars(
            select(ProductSourceRecord).join(Product).where(Product.source == parsed.source)
        )
    }
    counts = {"created": 0, "updated": 0, "unchanged": 0, "deactivated": 0}
    for row in parsed.rows:
        product = existing.pop(row["external_product_id"], None)
        original = {k: row[k] for k in ("product_type", "record", "grouped_ids")}
        if product is None:
            product = Product(
                external_product_id=row["external_product_id"],
                source=parsed.source,
                is_active=True,
            )
            _assign(product, row, RECORD_FIELDS)
            db.add(product)
            db.flush()
            db.add(ProductSourceRecord(product_id=product.id, **original))
            counts["created"] += 1
            continue
        changed = _assign(product, row, RECORD_FIELDS)
        changed = _assign(records[product.id], original, tuple(original)) or changed
        if not product.is_active:
            product.is_active = changed = True
        if changed:
            product.updated_at = datetime.now(UTC)
        counts["updated" if changed else "unchanged"] += 1
    for product in existing.values():
        if product.is_active:
            product.is_active = False
            product.updated_at = datetime.now(UTC)
            counts["deactivated"] += 1
    db.add(
        CatalogueImport(
            source=parsed.source,
            file_name=parsed.file_name,
            file_sha256=parsed.file_sha256,
            report={**parsed.report, "changes": counts},
        )
    )
    db.flush()
    return counts


def remove_source(db: Session, source: str) -> int:
    """Delete one source's products, and the cart lines and documents that refer to them."""
    removed = db.execute(delete(Product).where(Product.source == source)).rowcount
    db.flush()
    return removed


def build_documents(db: Session) -> dict[str, int]:
    """Bring product_documents in line with the active catalogue."""
    wanted: dict[tuple[str, str, int], tuple[int | None, Document]] = {}
    for product in db.scalars(select(Product).where(Product.is_active)).unique():
        for document in product_documents(product):
            key = (document.source_reference, document.document_type, document.chunk_index)
            wanted[key] = (product.id, document)
    for document in guide_documents():
        wanted[(document.source_reference, document.document_type, 0)] = (None, document)

    counts = {"created": 0, "updated": 0, "unchanged": 0, "deleted": 0}
    for stored in db.scalars(select(ProductDocument)):
        key = (stored.source_reference, stored.document_type, stored.chunk_index)
        match = wanted.pop(key, None)
        if match is None:
            db.delete(stored)
            counts["deleted"] += 1
            continue
        document = match[1]
        if stored.content_hash == document.content_hash and stored.meta == document.metadata:
            counts["unchanged"] += 1
            continue
        stored.content, stored.meta = document.content, document.metadata
        stored.content_hash = document.content_hash
        counts["updated"] += 1
    for product_id, document in wanted.values():
        db.add(
            ProductDocument(
                product_id=product_id,
                document_type=document.document_type,
                chunk_index=document.chunk_index,
                content=document.content,
                content_hash=document.content_hash,
                source=document.source,
                source_reference=document.source_reference,
                meta=document.metadata,
            )
        )
        counts["created"] += 1
    db.flush()
    return counts


def build_embeddings(db: Session, provider: EmbeddingProvider) -> dict[str, int]:
    """Embed documents that are new, changed, or not yet embedded with this model version."""
    current = {
        row.document_id: row
        for row in db.scalars(
            select(ProductEmbedding).where(
                ProductEmbedding.embedding_model == provider.model,
                ProductEmbedding.embedding_version == provider.version,
            )
        )
    }
    documents = [
        d
        for d in db.scalars(select(ProductDocument).order_by(ProductDocument.id))
        if d.meta.get("embed", True)
    ]
    stale = [
        d for d in documents if d.id not in current or current[d.id].content_hash != d.content_hash
    ]
    if stale:
        vectors = provider.embed_documents([d.content for d in stale])
        db.execute(
            delete(ProductEmbedding).where(
                ProductEmbedding.document_id.in_([d.id for d in stale]),
                ProductEmbedding.embedding_model == provider.model,
                ProductEmbedding.embedding_version == provider.version,
            )
        )
        db.add_all(
            ProductEmbedding(
                document_id=d.id,
                embedding=vector,
                dimension=len(vector),
                embedding_model=provider.model,
                embedding_version=provider.version,
                content_hash=d.content_hash,
            )
            for d, vector in zip(stale, vectors, strict=True)
        )
        db.flush()
    return {"embedded": len(stale), "unchanged": len(documents) - len(stale)}
