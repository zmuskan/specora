"""Relational schema. Product facts live in typed columns; documents and embeddings are derived."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


def _now() -> Mapped[datetime]:
    return mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class CatalogueImport(Base):
    """One row per import run. The newest id is the catalogue version used by caches."""

    __tablename__ = "catalogue_imports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source: Mapped[str] = mapped_column(String(64))
    file_name: Mapped[str] = mapped_column(String(255))
    file_sha256: Mapped[str] = mapped_column(String(64))
    report: Mapped[dict] = mapped_column(JSONB)
    created_at: Mapped[datetime] = _now()


class Product(Base):
    __tablename__ = "products"
    __table_args__ = (
        CheckConstraint("price IS NULL OR price > 0", name="ck_products_price_positive"),
        CheckConstraint(
            "availability IN ('in_stock', 'out_of_stock', 'unknown')",
            name="ck_products_availability",
        ),
        Index("ix_products_active_price", "is_active", "price"),
        Index("ix_products_brand_lower", text("lower(brand)")),
        Index("ix_products_category", "is_active", "category"),
        Index("ix_products_attributes", "attributes", postgresql_using="gin"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    external_product_id: Mapped[str] = mapped_column(String(64), unique=True)
    brand: Mapped[str] = mapped_column(String(80))
    model_name: Mapped[str] = mapped_column(String(500))
    title: Mapped[str] = mapped_column(String(500))
    category: Mapped[str] = mapped_column(String(40), server_default="phones")
    kind: Mapped[str | None] = mapped_column(String(40), index=True)
    description: Mapped[str | None] = mapped_column(Text)
    price: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    currency: Mapped[str | None] = mapped_column(String(3))  # NULL when there is no price
    availability: Mapped[str] = mapped_column(String(16), server_default="unknown")
    image_url: Mapped[str | None] = mapped_column(Text)
    # [{"url", "width", "height"}], the main picture first. Always the product's own pictures.
    images: Mapped[list] = mapped_column(JSONB, server_default="[]")
    # Normalised, category-specific facts. A missing key means "not listed".
    attributes: Mapped[dict] = mapped_column(JSONB, server_default="{}")
    # Attribute -> the source words it was read from.
    attribute_sources: Mapped[dict] = mapped_column(JSONB, server_default="{}")
    # Listings whose titles differ only in colour, size or pack. Worked out by the importer.
    family: Mapped[str | None] = mapped_column(String(200), index=True)
    source_url: Mapped[str | None] = mapped_column(Text)
    source: Mapped[str] = mapped_column(String(64))
    source_row: Mapped[int | None] = mapped_column(Integer)  # only for spreadsheet imports
    is_active: Mapped[bool] = mapped_column(Boolean, server_default="true")
    created_at: Mapped[datetime] = _now()
    updated_at: Mapped[datetime] = _now()

    # Phones only.
    spec: Mapped[ProductSpecification | None] = relationship(
        back_populates="product", cascade="all, delete-orphan", lazy="joined"
    )


class ProductSourceRecord(Base):
    """The record exactly as the source published it, apart from the normalised columns."""

    __tablename__ = "product_source_records"

    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), primary_key=True
    )
    product_type: Mapped[str | None] = mapped_column(String(80))
    record: Mapped[dict] = mapped_column(JSONB)
    # Other source records shown as this one product, such as one design for many phones.
    grouped_ids: Mapped[list] = mapped_column(JSONB, server_default="[]")
    imported_at: Mapped[datetime] = _now()


class ProductSpecification(Base):
    """Phone specifications. NULL always means "not listed", never "no"."""

    __tablename__ = "product_specifications"

    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), primary_key=True
    )
    ram_gb: Mapped[float | None] = mapped_column(Float)
    storage_gb: Mapped[float | None] = mapped_column(Float)
    processor: Mapped[str | None] = mapped_column(String(120))
    processor_tier: Mapped[str | None] = mapped_column(String(40))
    battery_mah: Mapped[float | None] = mapped_column(Float)
    display_size: Mapped[float | None] = mapped_column(Float)
    refresh_rate: Mapped[float | None] = mapped_column(Float)
    main_camera_mp: Mapped[float | None] = mapped_column(Float)
    weight_g: Mapped[float | None] = mapped_column(Float)
    supports_5g: Mapped[bool | None] = mapped_column(Boolean)
    supports_nfc: Mapped[bool | None] = mapped_column(Boolean)
    wireless_charging: Mapped[bool | None] = mapped_column(Boolean)
    dual_sim: Mapped[bool | None] = mapped_column(Boolean)
    water_resistance: Mapped[str | None] = mapped_column(String(16))
    # Parsed from the IP rating. An "X" digit is unknown and stays NULL.
    ip_dust: Mapped[int | None] = mapped_column(SmallInteger)
    ip_water: Mapped[int | None] = mapped_column(SmallInteger)
    operating_system: Mapped[str | None] = mapped_column(String(80))
    warranty_months: Mapped[float | None] = mapped_column(Float)
    delivery_days: Mapped[float | None] = mapped_column(Float)
    additional_attributes: Mapped[dict] = mapped_column(JSONB, server_default="{}")

    product: Mapped[Product] = relationship(back_populates="spec")


class ProductDocument(Base):
    """Searchable text built from catalogue fields. product_id is NULL for shopping guides."""

    __tablename__ = "product_documents"
    __table_args__ = (
        UniqueConstraint("source_reference", "document_type", "chunk_index", name="uq_document"),
        Index("ix_product_documents_product", "product_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    product_id: Mapped[int | None] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"))
    document_type: Mapped[str] = mapped_column(String(32))
    chunk_index: Mapped[int] = mapped_column(SmallInteger, server_default="0")
    content: Mapped[str] = mapped_column(Text)
    content_hash: Mapped[str] = mapped_column(String(64))
    source: Mapped[str] = mapped_column(String(64))
    source_reference: Mapped[str] = mapped_column(String(120))
    meta: Mapped[dict] = mapped_column("metadata", JSONB, server_default="{}")
    created_at: Mapped[datetime] = _now()


class ProductEmbedding(Base):
    __tablename__ = "product_embeddings"
    __table_args__ = (
        UniqueConstraint(
            "document_id", "embedding_model", "embedding_version", name="uq_embedding"
        ),
        Index("ix_embeddings_model", "embedding_model", "embedding_version"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("product_documents.id", ondelete="CASCADE"))
    # No fixed dimension, so the model can change without a migration. Every query filters on
    # model and version, so vectors from different models are never compared.
    embedding: Mapped[list[float]] = mapped_column(Vector())
    dimension: Mapped[int] = mapped_column(SmallInteger)
    embedding_model: Mapped[str] = mapped_column(String(120))
    embedding_version: Mapped[str] = mapped_column(String(80))
    content_hash: Mapped[str] = mapped_column(String(64))


class SearchQuery(Base):
    """Not linked to a shopping session on purpose."""

    __tablename__ = "search_queries"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    query_text: Mapped[str] = mapped_column(String(500))
    normalized_query: Mapped[str] = mapped_column(String(500))
    created_at: Mapped[datetime] = _now()


class SearchEvent(Base):
    __tablename__ = "search_events"
    __table_args__ = (Index("ix_search_events_query", "query_id"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    query_id: Mapped[int] = mapped_column(ForeignKey("search_queries.id", ondelete="CASCADE"))
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"))
    retrieval_rank: Mapped[int] = mapped_column(Integer)
    ranking_score: Mapped[float] = mapped_column(Float)
    interaction_type: Mapped[str] = mapped_column(String(24))


class ShoppingSession(Base):
    __tablename__ = "shopping_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    session_identifier: Mapped[str] = mapped_column(String(64), unique=True)
    conversation_state: Mapped[dict] = mapped_column(JSONB, server_default="{}")
    created_at: Mapped[datetime] = _now()
    updated_at: Mapped[datetime] = _now()


class CartItem(Base):
    __tablename__ = "cart_items"
    __table_args__ = (
        UniqueConstraint("session_id", "product_id", name="uq_cart_item"),
        CheckConstraint("quantity BETWEEN 1 AND 10", name="ck_cart_quantity"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("shopping_sessions.id", ondelete="CASCADE"))
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"))
    quantity: Mapped[int] = mapped_column(SmallInteger)

    product: Mapped[Product] = relationship(lazy="joined")
