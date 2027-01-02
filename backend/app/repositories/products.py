"""Catalogue queries. Hard requirements become SQL here, and nowhere else decides eligibility."""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from sqlalchemy import ColumnElement, Float, and_, cast, false, func, or_, select, true
from sqlalchemy.orm import Session

from app.models import CatalogueImport, Product, ProductDocument, ProductEmbedding
from app.models import ProductSpecification as Spec
from app.schemas.state import Constraints
from app.services.catalogue.fields import ATTRIBUTES, format_inr, format_mass, format_number
from app.services.catalogue.kinds import BY_KIND
from app.services.catalogue.taxonomy import BY_CATEGORY

# "S10" is not "S10 Plus", and "iPhone 11" is not "iPhone 11 Pro".
LATER_MODEL = r" *(?:pro|plus|max|ultra|lite|mini|prime|edge|neo|play|power|\+)\M"


@dataclass(frozen=True)
class Requirement:
    key: str
    label: str
    predicate: ColumnElement[bool]
    unknown: ColumnElement[bool]  # true when the catalogue does not list the value


@dataclass(frozen=True)
class FilterStep:
    key: str
    label: str
    before: int
    after: int
    unknown: int  # removed because the value is not listed

    @property
    def removed(self) -> int:
        return self.before - self.after


FLAG_LABELS = {
    "supports_5g": "5G",
    "supports_nfc": "NFC",
    "wireless_charging": "Wireless charging",
    "dual_sim": "Dual SIM",
}


def requirements(constraints: Constraints) -> list[Requirement]:
    """SQL comparisons with NULL are never true, so an unknown value never passes."""
    c = constraints
    found: list[Requirement] = []

    def add(key: str, label: str, column: Any, predicate: Any) -> None:
        found.append(Requirement(key, label, predicate, column.is_(None)))

    # What it is comes first, so later counts are about headphones and not the whole catalogue.
    if wanted := _product_requirement(c):
        found.append(wanted)
    found += [_attribute_requirement(key, text) for key, text in c.attributes.items()]
    if c.max_price is not None:
        add(
            "max_price",
            f"Up to {format_inr(c.max_price)}",
            Product.price,
            Product.price <= c.max_price,
        )
    if c.min_price is not None:
        add(
            "min_price",
            f"From {format_inr(c.min_price)}",
            Product.price,
            Product.price >= c.min_price,
        )
    for key, label, unit, column in (
        ("min_ram_gb", "RAM", "GB", Spec.ram_gb),
        ("min_storage_gb", "Storage", "GB", Spec.storage_gb),
        ("min_battery_mah", "Battery", "mAh", Spec.battery_mah),
        ("min_refresh_rate", "Refresh rate", "Hz", Spec.refresh_rate),
        ("min_main_camera_mp", "Main camera", "MP", Spec.main_camera_mp),
    ):
        value = getattr(c, key)
        if value is not None:
            add(key, f"{label}: {value} {unit} or more", column, column >= value)
    if c.max_weight_g is not None:
        add(
            "max_weight_g",
            f"Weight: up to {c.max_weight_g} g",
            Spec.weight_g,
            Spec.weight_g <= c.max_weight_g,
        )
    for key, label in FLAG_LABELS.items():
        value = getattr(c, key)
        if value is not None:
            column = getattr(Spec, key)
            add(key, label if value else f"No {label}", column, column.is_(value))
    if c.water_resistance is not None:
        dust, water = (None if d == "X" else int(d) for d in c.water_resistance[2:])
        parts = []
        if dust is not None:
            parts.append(Spec.ip_dust >= dust)
        if water is not None:
            parts.append(Spec.ip_water >= water)
        if parts:
            add(
                "water_resistance",
                f"{c.water_resistance} or better",
                Spec.water_resistance,
                and_(*parts),
            )
    if c.in_stock:
        found.append(
            Requirement(
                "in_stock",
                "In stock",
                Product.availability == "in_stock",
                Product.availability == "unknown",
            )
        )
    brand = func.lower(Product.brand)
    if c.brands_include:
        add(
            "brands_include",
            "Brand: " + " or ".join(c.brands_include),
            Product.brand,
            brand.in_([b.lower() for b in c.brands_include]),
        )
    if c.brands_exclude:
        add(
            "brands_exclude",
            "Not " + " or ".join(c.brands_exclude),
            Product.brand,
            brand.not_in([b.lower() for b in c.brands_exclude]),
        )
    return found


def _attribute_requirement(key: str, text: str) -> Requirement:
    field = ATTRIBUTES[key]
    column = Product.attributes[key]
    label = field.label
    predicate: ColumnElement[bool]
    if field.filter == "flag":
        predicate = column.as_string() == ("true" if text == "yes" else "false")
        label = label if text == "yes" else f"No {label}"
    elif field.filter in ("min", "max"):
        number = float(text[2:])
        value = cast(column.as_string(), Float)
        predicate = value >= number if text.startswith(">=") else value <= number
        shown = format_mass(number) if field.kind == "mass" else format_number(number) + field.unit
        label += f": {shown} or more" if text.startswith(">=") else f": up to {shown}"
    elif field.filter == "fits":
        # "iPhone 11" must not match a case that only fits the iPhone 11 Pro.
        words = r"[^a-z0-9]*".join(re.escape(w) for w in re.findall(r"[a-z0-9]+", text.lower()))
        predicate = column.as_string().op("~*")(rf"\m{words}\M(?!{LATER_MODEL})")
        label += f" {text}"
    else:
        wanted = text.split("|")
        predicate = func.lower(column.as_string()).in_([w.lower() for w in wanted])
        label += f": {' or '.join(wanted)}"
    # A product without the attribute gives NULL, which is never true.
    return Requirement(key, label, predicate, column.as_string().is_(None))


def _product_requirement(constraints: Constraints) -> Requirement | None:
    kinds, categories = constraints.kinds, constraints.categories
    if kinds:
        names = " or ".join(BY_KIND[k].plural for k in kinds)
        return Requirement(
            "kinds", names[0].upper() + names[1:], Product.kind.in_(kinds), Product.kind.is_(None)
        )
    if categories:
        names = " or ".join(BY_CATEGORY[c].label for c in categories)
        return Requirement("categories", names, Product.category.in_(categories), false())
    return None


def filter_ids(db: Session, constraints: Constraints) -> tuple[list[int], int, list[FilterStep]]:
    """Return eligible product ids, the catalogue size, and what each requirement removed."""
    wanted = requirements(constraints)
    counts = [func.count()]
    passed: list[ColumnElement[bool]] = []
    for requirement in wanted:
        counts.append(func.count().filter(*passed, requirement.unknown))
        passed.append(requirement.predicate)
        counts.append(func.count().filter(*passed))
    row = db.execute(
        select(*counts).select_from(Product).outerjoin(Spec).where(Product.is_active)
    ).one()
    steps: list[FilterStep] = []
    before = row[0]
    for index, requirement in enumerate(wanted):
        unknown, after = row[1 + 2 * index], row[2 + 2 * index]
        steps.append(FilterStep(requirement.key, requirement.label, before, after, unknown))
        before = after
    ids = db.scalars(
        select(Product.id).outerjoin(Spec).where(Product.is_active, *passed).order_by(Product.id)
    )
    return list(ids), row[0], steps


def load_products(db: Session, ids: Sequence[int]) -> list[Product]:
    """Full rows in the order of the ids given."""
    found = {p.id: p for p in db.scalars(select(Product).where(Product.id.in_(ids))).unique()}
    return [found[i] for i in ids if i in found]


def filter_products(
    db: Session, constraints: Constraints
) -> tuple[list[Product], int, list[FilterStep]]:
    """The same with full rows. For small catalogues and for checks."""
    ids, size, steps = filter_ids(db, constraints)
    return load_products(db, ids), size, steps


def get_products(
    db: Session, external_ids: Sequence[str], active_only: bool = True
) -> list[Product]:
    """In the order asked for. Unknown IDs are left out."""
    query = select(Product).where(Product.external_product_id.in_(external_ids))
    if active_only:
        query = query.where(Product.is_active)
    found = {p.external_product_id: p for p in db.scalars(query).unique()}
    return [found[i] for i in dict.fromkeys(external_ids) if i in found]


def latest_import(db: Session) -> CatalogueImport | None:
    return db.scalar(select(CatalogueImport).order_by(CatalogueImport.id.desc()).limit(1))


def catalogue_version(db: Session) -> int:
    return db.scalar(select(func.max(CatalogueImport.id))) or 0


def related_products(
    db: Session,
    product: Product,
    limit: int,
    cheaper: bool = False,
    constraints: Constraints | None = None,
) -> list[Product]:
    """The same kind of product, nearest in price, or nearest in meaning when no price is listed.

    `cheaper` looks only below this product's price, so it needs one. `constraints` are the
    shopper's requirements, which still hold. Nothing listed as out of stock is suggested.
    """
    if product.price is None:
        return [] if cheaper else _similar_products(db, product, limit, constraints)
    price = float(product.price)
    near = (
        and_(Product.price < product.price, Product.price >= price * 0.6)
        if cheaper
        else Product.price.between(price * 0.8, price * 1.2)
    )
    query = (
        select(Product)
        .outerjoin(Spec)
        .where(
            Product.is_active,
            Product.id != product.id,
            Product.category == product.category,
            Product.availability == "in_stock",
            near,
        )
        .order_by(func.abs(Product.price - product.price), Product.id)
        .limit(limit)
    )
    if product.kind:
        query = query.where(Product.kind == product.kind)
    if product.spec is not None and product.spec.supports_5g is not None:
        query = query.where(Spec.supports_5g.is_(product.spec.supports_5g))
    for requirement in requirements(constraints) if constraints else ():
        query = query.where(requirement.predicate)
    return list(db.scalars(query).unique())


def _similar_products(
    db: Session, product: Product, limit: int, constraints: Constraints | None
) -> list[Product]:
    """Closest listings by meaning among the same kind, one per design."""
    own = db.execute(
        select(ProductEmbedding)
        .join(ProductDocument, ProductDocument.id == ProductEmbedding.document_id)
        .where(ProductDocument.product_id == product.id, ProductDocument.chunk_index == 0)
        .order_by(ProductEmbedding.id.desc())
        .limit(1)
    ).scalar()
    if own is None:
        return []
    query = (
        select(Product)
        .outerjoin(Spec)
        .join(ProductDocument, ProductDocument.product_id == Product.id)
        .join(ProductEmbedding, ProductEmbedding.document_id == ProductDocument.id)
        .where(
            Product.is_active,
            Product.id != product.id,
            Product.category == product.category,
            Product.kind == product.kind if product.kind else true(),
            Product.availability != "out_of_stock",
            or_(Product.family.is_(None), Product.family != (product.family or "")),
            ProductEmbedding.embedding_model == own.embedding_model,
            ProductEmbedding.embedding_version == own.embedding_version,
        )
        .order_by(ProductEmbedding.embedding.cosine_distance(own.embedding), Product.id)
        .limit(limit * 6)
    )
    for requirement in requirements(constraints) if constraints else ():
        query = query.where(requirement.predicate)
    found: list[Product] = []
    families: set[str] = set()
    for candidate in db.scalars(query).unique():
        if candidate.family and candidate.family in families:
            continue
        families.add(candidate.family or "")
        found.append(candidate)
    return found[:limit]


def other_versions(db: Session, product: Product, limit: int) -> list[Product]:
    """Listings of the same design in another colour, size or pack, as the importer grouped them."""
    if not product.family:
        return []
    return list(
        db.scalars(
            select(Product)
            .where(
                Product.is_active,
                Product.family == product.family,
                Product.category == product.category,
                Product.id != product.id,
            )
            .order_by(Product.title, Product.id)
            .limit(limit)
        ).unique()
    )
