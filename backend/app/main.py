from __future__ import annotations

import logging
import re
import time
import uuid

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import cart, catalogue, search
from app.core.config import Settings, get_settings
from app.core.errors import add_error_handlers
from app.core.logging import configure_logging, log, logger, request_id
from app.core.ratelimit import RateLimiter
from app.schemas.api import ErrorResponse

MAX_BODY_BYTES = 64 * 1024


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.log_level)
    app = FastAPI(
        title="Specora API",
        version="1.0.0",
        description="Smartphone catalogue, hybrid search, evidence-backed answers and a cart.",
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
        redoc_url=None,
        responses={code: {"model": ErrorResponse} for code in (404, 409, 422, 429, 503)},
    )
    app.state.limiter = RateLimiter(settings.rate_limit_per_minute)

    @app.middleware("http")
    async def observe(request: Request, call_next):
        supplied = request.headers.get("x-request-id", "")
        identifier = supplied if re.fullmatch(r"[\w-]{8,64}", supplied) else uuid.uuid4().hex
        token = request_id.set(identifier)
        start = time.perf_counter()
        try:
            length = request.headers.get("content-length", "0")
            if not length.isdigit() or int(length) > MAX_BODY_BYTES:
                response = JSONResponse(
                    {
                        "error": "too_large",
                        "message": "The request is too large.",
                        "request_id": identifier,
                    },
                    413,
                )
            else:
                try:
                    response = await call_next(request)
                except Exception as error:
                    logger.log(logging.ERROR, "unhandled_error", exc_info=error)
                    response = JSONResponse(
                        {
                            "error": "internal_error",
                            "message": "Something went wrong.",
                            "request_id": identifier,
                        },
                        500,
                    )
            response.headers["x-request-id"] = identifier
            response.headers["x-content-type-options"] = "nosniff"
            response.headers.setdefault("cache-control", "no-store")
            # The path only: query strings hold what the shopper typed.
            log(
                "request",
                method=request.method,
                path=request.url.path,
                status=response.status_code,
                latency_ms=round((time.perf_counter() - start) * 1000, 1),
            )
            return response
        finally:
            request_id.reset(token)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=["content-type"],
    )
    add_error_handlers(app)
    for module in (catalogue, search, cart):
        app.include_router(module.router, prefix="/api")
    return app


app = create_app()
