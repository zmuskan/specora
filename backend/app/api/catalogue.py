from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Path, Query
from pydantic import ValidationError
from sqlalchemy import ARRAY, Integer, cast, func, select

from app.api.deps import Config, Db
from app.core.errors import ApiError
from app.models import Product, ProductEmbedding, ProductSourceRecord
from app.models import ProductSpecification as Spec
from app.repositories.products import (
    filter_ids,
    get_products,
    latest_import,
    load_products,
    other_versions,
    related_products,
)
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
from app.services.catalogue.categories import list_categories, list_facets
from app.services.catalogue.presenter import card, detail, source_info
from app.services.catalogue.sources import DEMO_SOURCE, source
from app.services.catalogue.standing import standing
from app.services.comparison.service import compare
from app.services.recommendations.engine import rank
from app.services.retrieval.embeddings import get_embedding_provider
from app.services.retrieval.service import get_index

router = APIRouter()
RELATED = 4
VERSIONS = 12


def _info(db) -> CatalogueInfo:
    last = latest_import(db)
    total, categories, priced, samples, example = db.execute(
        select(
            func.count(),
            func.count(Product.category.distinct()),
            func.count(Product.price),
            func.count().filter(Product.source == DEMO_SOURCE),
            # The largest source is the one the shop credits.
            func.mode().within_group(Product.source),
        ).where(Product.is_active)
    ).one()
    key = example or (last.source if last else None)
    return CatalogueInfo(
        source=key,
        is_demonstration=bool(total) and samples == total,
        samples=samples,
        products=total,
        categories=categories,
        has_prices=priced > 0,
        source_info=source_info(source(key)) if key else None,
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
    page: Annotated[int, Query(ge=1, le=5000)] = 1,
    page_size: Annotated[int, Query(ge=1, le=48)] = 12,
    sort_by: SortBy = "price_low",
    brand: Annotated[str | None, Query(max_length=80)] = None,
    in_stock: bool = False,
) -> ProductPage:
    constraints = Constraints(brands_include=[brand] if brand else [], in_stock=in_stock or None)
    ids, _, _ = filter_ids(db, constraints)
    index = get_index(db)
    found = [index.facts[i] for i in ids if i in index.facts]
    ordered = rank(found, ShoppingState(sort_by=sort_by), None, index.browse)
    start = (page - 1) * page_size
    return ProductPage(
        items=[
            card(p)
            for p in load_products(db, [r.product.id for r in ordered[start : start + page_size]])
        ],
        total=len(ordered),
        page=page,
        page_size=page_size,
    )


@router.get("/products/{product_id}", response_model=ProductDetail, tags=["catalogue"])
def product(
    db: Db, product_id: Annotated[str, Path(pattern=r"^[A-Za-z0-9._-]{1,64}$")]
) -> ProductDetail:
    found = get_products(db, [product_id])
    if not found:
        raise ApiError(404, "product_not_found", "That product is not in the catalogue.")
    item = found[0]
    grouped = db.scalar(
        select(func.jsonb_array_length(ProductSourceRecord.grouped_ids)).where(
            ProductSourceRecord.product_id == item.id
        )
    )
    return detail(
        item,
        related_products(db, item, RELATED),
        *standing(get_index(db).facts.values(), item),
        versions=other_versions(db, item, VERSIONS),
        grouped_listings=1 + (grouped or 0),
    )


@router.get("/categories", response_model=list[Category], tags=["catalogue"])
def categories(db: Db) -> list[Category]:
    return list_categories(get_index(db))


@router.get("/filters", response_model=FilterOptions, tags=["catalogue"])
def filters(
    db: Db,
    categories: Annotated[list[str] | None, Query(max_length=12)] = None,
    kinds: Annotated[list[str] | None, Query(max_length=12)] = None,
) -> FilterOptions:
    """Filters for the shelves or kinds in view, counted from the products on them."""
    try:
        scope = Constraints(categories=categories or [], kinds=kinds or [])
    except ValidationError as error:
        raise ApiError(422, "invalid_request", "That category does not exist.") from error
    index = get_index(db)
    ids, _, _ = filter_ids(db, scope)
    inside = [index.facts[i] for i in ids if i in index.facts]
    active = Product.id == func.any(cast(ids, ARRAY(Integer)))
    brands = db.execute(
        select(Product.brand, func.count())
        .where(active)
        .group_by(Product.brand)
        .order_by(func.count().desc(), Product.brand)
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
        facets=list_facets(inside, scope.shelves()),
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
        raise ApiError(422, "invalid_request", "Choose two or three different products.")
    found = get_products(db, wanted)
    if len(found) != len(wanted):
        missing = set(wanted) - {p.external_product_id for p in found}
        raise ApiError(
            404, "product_not_found", f"Not in the catalogue: {', '.join(sorted(missing))}."
        )
    return compare(db, found)
