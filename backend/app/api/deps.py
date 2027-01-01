from __future__ import annotations

from typing import Annotated

from fastapi import Cookie, Depends, Request, Response
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.errors import ApiError
from app.core.ratelimit import RateLimiter
from app.db.session import get_db
from app.models import ShoppingSession
from app.services.cart import service as carts

SESSION_COOKIE = "specora_session"
COOKIE_DAYS = 30

Db = Annotated[Session, Depends(get_db)]
Config = Annotated[Settings, Depends(get_settings)]


def existing_session(
    db: Db, specora_session: Annotated[str | None, Cookie()] = None
) -> ShoppingSession | None:
    return carts.find_session(db, specora_session)


CurrentSession = Annotated[ShoppingSession | None, Depends(existing_session)]


def required_session(
    db: Db, settings: Config, response: Response, session: CurrentSession
) -> ShoppingSession:
    """Create a session only when there is something to save, so browsing sets no cookie."""
    if session is None:
        session = carts.create_session(db)
        response.set_cookie(
            SESSION_COOKIE,
            session.session_identifier,
            max_age=COOKIE_DAYS * 86_400,
            httponly=True,
            samesite="lax",
            secure=settings.session_cookie_secure,
            path="/",
        )
    return session


SavedSession = Annotated[ShoppingSession, Depends(required_session)]


def rate_limit(request: Request, settings: Config) -> None:
    limiter: RateLimiter = request.app.state.limiter
    limiter.limit = settings.rate_limit_per_minute
    wait = limiter.retry_after(request.client.host if request.client else "unknown")
    if wait is not None:
        raise ApiError(
            429,
            "too_many_requests",
            "Too many searches. Please wait a moment.",
            {"Retry-After": str(int(wait) + 1)},
        )
