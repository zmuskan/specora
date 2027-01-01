"""Catalogue queries. Hard requirements become SQL here, and nowhere else decides eligibility."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from sqlalchemy import ColumnElement, and_, func, select
from sqlalchemy.orm import Session

from app.models import CatalogueImport, Product
from app.models import ProductSpecification as Spec
from app.schemas.state import Constraints
from app.services.catalogue.fields import format_inr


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


def filter_products(
    db: Session, constraints: Constraints
) -> tuple[list[Product], int, list[FilterStep]]:
    """Return eligible products, the catalogue size, and what each requirement removed."""
    wanted = requirements(constraints)
    counts = [func.count()]
    passed: list[ColumnElement[bool]] = []
    for requirement in wanted:
        counts.append(func.count().filter(*passed, requirement.unknown))
        passed.append(requirement.predicate)
        counts.append(func.count().filter(*passed))
    row = db.execute(select(*counts).select_from(Product).join(Spec).where(Product.is_active)).one()
    steps: list[FilterStep] = []
    before = row[0]
    for index, requirement in enumerate(wanted):
        unknown, after = row[1 + 2 * index], row[2 + 2 * index]
        steps.append(FilterStep(requirement.key, requirement.label, before, after, unknown))
        before = after
    products = (
        db.scalars(
            select(Product).join(Spec).where(Product.is_active, *passed).order_by(Product.id)
        )
        .unique()
        .all()
    )
    return list(products), row[0], steps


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
    """In-stock phones with the same 5G support and a similar price. Needs a listed price.

    `cheaper` looks only below this phone's price, and further down. `constraints` are the
    shopper's requirements, which still hold.
    """
    if product.price is None:
        return []
    price = float(product.price)
    near = (
        and_(Product.price < product.price, Product.price >= price * 0.6)
        if cheaper
        else Product.price.between(price * 0.8, price * 1.2)
    )
    query = (
        select(Product)
        .join(Spec)
        .where(
            Product.is_active, Product.id != product.id, Product.availability == "in_stock", near
        )
        .order_by(func.abs(Product.price - product.price), Product.id)
        .limit(limit)
    )
    if product.spec.supports_5g is not None:
        query = query.where(Spec.supports_5g.is_(product.spec.supports_5g))
    for requirement in requirements(constraints) if constraints else ():
        query = query.where(requirement.predicate)
    return list(db.scalars(query).unique())
