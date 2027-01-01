from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Path, Query
from sqlalchemy import func, select

from app.api.deps import Config, Db
from app.core.errors import ApiError
from app.models import Product, ProductEmbedding
from app.models import ProductSpecification as Spec
from app.repositories.products import filter_products, get_products, latest_import
from app.schemas.api import (
    BrandCount,
    CatalogueInfo,
    Category,
    CompareRequest,
    CompareResponse,
    FilterOptions,
    Health,
    ProductDetail,
    ProductPage,
)
from app.schemas.state import Constraints, ShoppingState, SortBy
from app.services.catalogue.categories import list_categories
from app.services.catalogue.presenter import card, detail
from app.services.catalogue.standing import standing
from app.services.comparison.service import compare
from app.services.ingestion.pipeline import DEMO_SOURCE
from app.services.recommendations.engine import rank
from app.services.retrieval.embeddings import get_embedding_provider

router = APIRouter()
RELATED = 4


def _info(db) -> CatalogueInfo:
    last = latest_import(db)
    total = db.scalar(select(func.count()).select_from(Product).where(Product.is_active))
    return CatalogueInfo(
        source=last.source if last else None,
        is_demonstration=bool(last and last.source == DEMO_SOURCE),
        products=total or 0,
    )


@router.get("/health", response_model=Health, tags=["system"])
def health(db: Db, settings: Config) -> Health:
    """Returns 503 if the database is unreachable."""
    info = _info(db)
    provider = get_embedding_provider(settings)
    dense = bool(
        provider
        and db.scalar(
            select(ProductEmbedding.id)
            .where(
                ProductEmbedding.embedding_model == provider.model,
                ProductEmbedding.embedding_version == provider.version,
            )
            .limit(1)
        )
    )
    return Health(
        status="ok" if info.products and (dense or provider is None) else "degraded",
        database=True,
        catalogue=info,
        dense_retrieval=dense,
        generation_provider=settings.generation_provider != "none",
    )


@router.get("/catalogue", response_model=CatalogueInfo, tags=["catalogue"])
def catalogue(db: Db) -> CatalogueInfo:
    return _info(db)


@router.get("/products", response_model=ProductPage, tags=["catalogue"])
def products(
    db: Db,
    page: Annotated[int, Query(ge=1, le=500)] = 1,
    page_size: Annotated[int, Query(ge=1, le=48)] = 12,
    sort_by: SortBy = "price_low",
    brand: Annotated[str | None, Query(max_length=80)] = None,
    in_stock: bool = False,
) -> ProductPage:
    constraints = Constraints(brands_include=[brand] if brand else [], in_stock=in_stock or None)
    found, _, _ = filter_products(db, constraints)
    ordered = rank(found, ShoppingState(sort_by=sort_by), None)
    start = (page - 1) * page_size
    return ProductPage(
        items=[card(r.product) for r in ordered[start : start + page_size]],
        total=len(ordered),
        page=page,
        page_size=page_size,
    )


def _related(db, product: Product) -> list[Product]:
    """Phones with a similar price and the same 5G support. Needs a listed price."""
    if product.price is None:
        return []
    query = (
        select(Product)
        .join(Spec)
        .where(
            Product.is_active,
            Product.id != product.id,
            Product.availability == "in_stock",
            Product.price.between(float(product.price) * 0.8, float(product.price) * 1.2),
        )
        .order_by(func.abs(Product.price - product.price), Product.id)
        .limit(RELATED)
    )
    if product.spec.supports_5g is not None:
        query = query.where(Spec.supports_5g.is_(product.spec.supports_5g))
    return list(db.scalars(query).unique())


@router.get("/products/{product_id}", response_model=ProductDetail, tags=["catalogue"])
def product(
    db: Db, product_id: Annotated[str, Path(pattern=r"^[A-Za-z0-9._-]{1,64}$")]
) -> ProductDetail:
    found = get_products(db, [product_id])
    if not found:
        raise ApiError(404, "product_not_found", "That phone is not in the catalogue.")
    return detail(found[0], _related(db, found[0]), *standing(db, found[0]))


@router.get("/categories", response_model=list[Category], tags=["catalogue"])
def categories(db: Db) -> list[Category]:
    return list_categories(db)


@router.get("/filters", response_model=FilterOptions, tags=["catalogue"])
def filters(db: Db) -> FilterOptions:
    active = Product.is_active
    brands = db.execute(
        select(Product.brand, func.count())
        .where(active)
        .group_by(Product.brand)
        .order_by(Product.brand)
    ).all()
    low, high, total = db.execute(
        select(func.min(Product.price), func.max(Product.price), func.count()).where(active)
    ).one()

    def values(column) -> list:
        return list(
            db.scalars(
                select(column)
                .join(Product)
                .where(active, column.is_not(None))
                .distinct()
                .order_by(column)
            )
        )

    return FilterOptions(
        brands=[BrandCount(name=name, count=count) for name, count in brands],
        price_min=float(low) if low is not None else None,
        price_max=float(high) if high is not None else None,
        ram_gb=[int(v) for v in values(Spec.ram_gb) if v >= 1],
        storage_gb=[int(v) for v in values(Spec.storage_gb)],
        water_ratings=[v for v in values(Spec.water_resistance) if v.startswith("IP")],
        total=total,
    )


@router.post("/compare", response_model=CompareResponse, tags=["compare"])
def compare_products(db: Db, body: CompareRequest) -> CompareResponse:
    wanted = list(dict.fromkeys(body.product_ids))
    if len(wanted) < 2:
        raise ApiError(422, "invalid_request", "Choose two or three different phones.")
    found = get_products(db, wanted)
    if len(found) != len(wanted):
        missing = set(wanted) - {p.external_product_id for p in found}
        raise ApiError(
            404, "product_not_found", f"Not in the catalogue: {', '.join(sorted(missing))}."
        )
    return compare(db, found)
