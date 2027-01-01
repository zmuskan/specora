from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Path

from app.api.deps import CurrentSession, Db, SavedSession
from app.core.errors import ApiError
from app.schemas.api import Cart, CartAdd, CartUpdate, CheckoutPreview
from app.services.cart import service

router = APIRouter()
ItemId = Annotated[int, Path(ge=1, le=2_147_483_647)]


@router.get("/cart", response_model=Cart, tags=["cart"])
def get_cart(db: Db, session: CurrentSession) -> Cart:
    return service.view(db, session)


@router.post("/cart/items", response_model=Cart, status_code=201, tags=["cart"])
def add_item(db: Db, session: SavedSession, body: CartAdd) -> Cart:
    service.add(db, session, body.product_id, body.quantity)
    db.commit()
    return service.view(db, session)


@router.patch("/cart/items/{item_id}", response_model=Cart, tags=["cart"])
def update_item(db: Db, session: CurrentSession, item_id: ItemId, body: CartUpdate) -> Cart:
    service.update(db, session, item_id, body.quantity)
    db.commit()
    return service.view(db, session)


@router.delete("/cart/items/{item_id}", response_model=Cart, tags=["cart"])
def remove_item(db: Db, session: CurrentSession, item_id: ItemId) -> Cart:
    service.remove(db, session, item_id)
    db.commit()
    return service.view(db, session)


@router.post("/checkout/preview", response_model=CheckoutPreview, tags=["cart"])
def checkout_preview(db: Db, session: CurrentSession) -> CheckoutPreview:
    """Totals only. Nothing is ordered, reserved, charged or stored."""
    cart = service.view(db, session)
    if not cart.items:
        raise ApiError(409, "cart_empty", "Your cart is empty.")
    return CheckoutPreview(
        notice="This is a checkout preview. No order is placed and no payment is taken.",
        cart=cart,
    )
