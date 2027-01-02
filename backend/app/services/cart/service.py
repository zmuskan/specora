"""Shopping sessions and carts. Prices always come from the database, never from the browser."""

from __future__ import annotations

import secrets
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.models import CartItem, Product, ShoppingSession
from app.repositories.products import get_products
from app.schemas.api import MAX_QUANTITY, Cart, CartLine
from app.services.catalogue.fields import format_inr
from app.services.catalogue.presenter import card
from app.services.catalogue.sources import source


def find_session(db: Session, identifier: str | None) -> ShoppingSession | None:
    if not identifier or len(identifier) > 64:
        return None
    return db.scalar(
        select(ShoppingSession).where(ShoppingSession.session_identifier == identifier)
    )


def create_session(db: Session) -> ShoppingSession:
    session = ShoppingSession(session_identifier=secrets.token_urlsafe(32), conversation_state={})
    db.add(session)
    db.flush()
    return session


def _problem(product: Product) -> str | None:
    if not product.is_active:
        return "This product is no longer in the catalogue."
    if product.price is None:
        return "This product has no listed price."
    if product.availability == "out_of_stock":
        return "This product is out of stock."
    if product.availability == "unknown":
        return "The catalogue does not say whether this product is in stock."
    return None


def _can_save(product: Product) -> bool:
    """A reference catalogue sells nothing, so its products can be kept as a list of choices."""
    return product.is_active and source(product.source).reference_only


def view(db: Session, session: ShoppingSession | None) -> Cart:
    items = (
        []
        if session is None
        else db.scalars(
            select(CartItem).where(CartItem.session_id == session.id).order_by(CartItem.id)
        )
        .unique()
        .all()
    )
    lines = []
    subtotal = Decimal(0)
    for item in items:
        problem = _problem(item.product)
        total = None if problem else item.product.price * item.quantity
        subtotal += total or 0
        lines.append(
            CartLine(
                id=item.id,
                product=card(item.product),
                quantity=item.quantity,
                line_total=float(total) if total is not None else None,
                line_total_display=format_inr(total) if total is not None else "Not listed",
                purchasable=problem is None,
                problem=problem,
            )
        )
    priced = not lines or any(line.line_total is not None for line in lines)
    return Cart(
        items=lines,
        item_count=sum(line.quantity for line in lines),
        subtotal=float(subtotal) if priced else None,
        subtotal_display=format_inr(subtotal) if priced else "No prices listed",
    )


def add(db: Session, session: ShoppingSession, product_id: str, quantity: int) -> None:
    products = get_products(db, [product_id])
    if not products:
        raise ApiError(404, "product_not_found", "That product is not in the catalogue.")
    product = products[0]
    if (problem := _problem(product)) and not _can_save(product):
        raise ApiError(409, "not_purchasable", problem)
    # One statement, so two quick clicks cannot lose an update or pass the limit.
    statement = insert(CartItem).values(
        session_id=session.id, product_id=product.id, quantity=quantity
    )
    added = db.execute(
        statement.on_conflict_do_update(
            constraint="uq_cart_item",
            set_={"quantity": CartItem.quantity + quantity},
            where=CartItem.quantity + quantity <= MAX_QUANTITY,
        ).returning(CartItem.id)
    ).first()
    if added is None:
        raise ApiError(
            409, "quantity_limit", f"You can have up to {MAX_QUANTITY} of one product in the cart."
        )
    session.updated_at = func.now()


def _own_item(db: Session, session: ShoppingSession | None, item_id: int) -> CartItem:
    item = (
        None
        if session is None
        else db.scalar(
            select(CartItem).where(CartItem.id == item_id, CartItem.session_id == session.id)
        )
    )
    if item is None:
        raise ApiError(404, "cart_item_not_found", "That item is not in your cart.")
    return item


def update(db: Session, session: ShoppingSession | None, item_id: int, quantity: int) -> None:
    _own_item(db, session, item_id).quantity = quantity
    db.flush()


def remove(db: Session, session: ShoppingSession | None, item_id: int) -> None:
    db.delete(_own_item(db, session, item_id))
    db.flush()
