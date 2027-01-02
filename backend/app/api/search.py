from __future__ import annotations

import logging
from typing import Annotated, Any

from fastapi import APIRouter, BackgroundTasks, Depends, Query
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy import func
from sqlalchemy.exc import SQLAlchemyError

from app.api.deps import Config, Db, SavedSession, rate_limit
from app.core.errors import ApiError
from app.core.logging import log
from app.db.session import session_factory
from app.models import SearchEvent, SearchQuery
from app.schemas.api import (
    ChatRequest,
    ChatResponse,
    RecommendationRequest,
    SearchRequest,
    SearchResponse,
)
from app.schemas.state import Constraints, Preference, ShoppingState, SortBy
from app.services.catalogue.fields import normalize_text
from app.services.catalogue.presenter import card, grounded
from app.services.query_understanding.interpretation import apply
from app.services.query_understanding.model import interpret_message
from app.services.rag.assistant import respond
from app.services.rag.providers import get_generation_provider
from app.services.recommendations.engine import search
from app.services.retrieval.service import get_index

router = APIRouter(dependencies=[Depends(rate_limit)])


class SearchParams(BaseModel):
    """Flat query string form of the shopping state, so a search can be bookmarked."""

    model_config = ConfigDict(extra="forbid")

    q: str = Field("", max_length=500)
    # True: read q as a sentence. False: q is search text and the other values are the filters.
    interpret: bool = True
    page: int = Field(1, ge=1, le=5000)
    page_size: int = Field(12, ge=1, le=48)
    sort_by: SortBy | None = None
    kind_words: str = Field("", max_length=80)  # how the kind was named, which orders equals
    preferences: list[Preference] = Field(default_factory=list, max_length=6)
    max_price: int | None = Field(None, gt=0, le=10_000_000)
    min_price: int | None = Field(None, gt=0, le=10_000_000)
    min_ram_gb: int | None = Field(None, gt=0, le=1024)
    min_storage_gb: int | None = Field(None, gt=0, le=16_384)
    min_battery_mah: int | None = Field(None, gt=0, le=100_000)
    min_refresh_rate: int | None = Field(None, gt=0, le=1000)
    min_main_camera_mp: int | None = Field(None, gt=0, le=1000)
    max_weight_g: int | None = Field(None, gt=0, le=5000)
    supports_5g: bool | None = None
    supports_nfc: bool | None = None
    wireless_charging: bool | None = None
    dual_sim: bool | None = None
    water_resistance: str | None = Field(None, pattern=r"^IP[0-6X][0-9X]$")
    in_stock: bool | None = None
    brands_include: list[str] = Field(default_factory=list, max_length=20)
    brands_exclude: list[str] = Field(default_factory=list, max_length=20)
    categories: list[str] = Field(default_factory=list, max_length=12)
    kinds: list[str] = Field(default_factory=list, max_length=12)
    # One per requirement, such as "power_w:>=1500" or "colour:black|white".
    attributes: list[str] = Field(default_factory=list, max_length=12)

    def manual(self) -> dict[str, Any]:
        values = {name: getattr(self, name) for name in Constraints.model_fields}
        pairs = [text.partition(":") for text in self.attributes]
        values["attributes"] = {key: value for key, _, value in pairs} or None
        return {k: v for k, v in values.items() if v is not None and v != []}


def _record(query: str, hits: list[tuple[int, int, float]]) -> None:
    """Best effort, after the response. No session or address is stored with a query."""
    try:
        with session_factory().begin() as db:
            row = SearchQuery(query_text=query[:500], normalized_query=normalize_text(query)[:500])
            db.add(row)
            db.flush()
            db.add_all(
                SearchEvent(
                    query_id=row.id,
                    product_id=product_id,
                    retrieval_rank=position,
                    ranking_score=score,
                    interaction_type="impression",
                )
                for position, product_id, score in hits
            )
    except SQLAlchemyError as error:
        log("search_event_failed", logging.WARNING, error=type(error).__name__)


def _merge(current: Constraints, manual: dict[str, Any]) -> Constraints:
    values = {**current.model_dump(), **manual}
    values["attributes"] = {**current.attributes, **manual.get("attributes", {})}
    try:
        return Constraints(**values)
    except ValidationError as error:
        raise ApiError(422, "invalid_request", "One of those filters is not valid.") from error


def _run(
    db,
    settings,
    tasks: BackgroundTasks,
    query: str,
    state: ShoppingState,
    interpret: bool,
    manual: dict[str, Any],
    sort_by: str | None,
    page: int,
    page_size: int,
) -> SearchResponse:
    notes: list[str] = []
    interpreter = "rules"
    clarification = None
    if interpret and query.strip():
        understood = interpret_message(
            query, get_index(db).vocabulary, state, get_generation_provider(settings)
        )
        interpreter, notes = understood.interpreter, understood.notes
        clarification = understood.clarification
        if understood.intent in ("compare", "product_question", "explain", "guide_question"):
            # The search box lists products. Questions are for Shoppie.
            titles = dict(get_index(db).vocabulary.titles)
            names = [titles[i] for i in understood.product_ids if i in titles]
            understood.search_text = names[0] if len(names) == 1 else normalize_text(query)[:300]
            understood.intent = "search"
        state = apply(understood, state)
    elif query.strip():
        state = state.model_copy(update={"search_text": query.strip()[:300]})
    if manual:
        # A filter set by hand wins over the sentence.
        state = state.model_copy(update={"constraints": _merge(state.constraints, manual)})
    if sort_by:
        state = state.model_copy(update={"sort_by": sort_by})

    if clarification and not state.constraints.active() and not state.search_text:
        response, _ = search(db, settings, ShoppingState(), page, 1, notes, interpreter)
        return response.model_copy(
            update={
                "status": "clarification",
                "message": clarification,
                "items": [],
                "total": 0,
                "state": state,
                "clarification": clarification,
            }
        )
    response, selection = search(db, settings, state, page, page_size, notes, interpreter)
    response.clarification = clarification
    if settings.record_search_events and query.strip() and page == 1:
        hits = [(i, r.product.id, r.score) for i, r in enumerate(selection.ranked[:10], start=1)]
        tasks.add_task(_record, query, hits)
    return response


@router.get("/search", response_model=SearchResponse, tags=["search"])
def search_get(
    db: Db, settings: Config, tasks: BackgroundTasks, params: Annotated[SearchParams, Query()]
) -> SearchResponse:
    state = ShoppingState(preferences=params.preferences, kind_words=params.kind_words)
    return _run(
        db,
        settings,
        tasks,
        params.q,
        state,
        params.interpret,
        params.manual(),
        params.sort_by,
        params.page,
        params.page_size,
    )


@router.post("/search/query", response_model=SearchResponse, tags=["search"])
def search_post(
    db: Db, settings: Config, tasks: BackgroundTasks, body: SearchRequest
) -> SearchResponse:
    """Apply a sentence to an existing state."""
    return _run(
        db,
        settings,
        tasks,
        body.query,
        body.state or ShoppingState(),
        True,
        {},
        None,
        body.page,
        body.page_size,
    )


@router.post("/recommendations", response_model=SearchResponse, tags=["search"])
def recommendations(
    db: Db, settings: Config, tasks: BackgroundTasks, body: RecommendationRequest
) -> SearchResponse:
    return _run(
        db,
        settings,
        tasks,
        body.query,
        body.state or ShoppingState(),
        True,
        {},
        None,
        1,
        body.limit,
    )


@router.post("/chat", response_model=ChatResponse, tags=["assistant"])
def chat(db: Db, settings: Config, session: SavedSession, body: ChatRequest) -> ChatResponse:
    state = body.state or ShoppingState.model_validate(session.conversation_state or {})
    reply = respond(db, settings, body.message, state, body.focus)
    session.conversation_state = reply.state.model_dump(mode="json")
    session.updated_at = func.now()
    db.commit()
    answer = grounded(reply.answer, reply.evidence)
    answer.text = " ".join(part for part in (reply.lead, answer.text) if part)
    return ChatResponse(
        intent=reply.intent,
        reply=answer,
        state=reply.state,
        products=[card(p) for p in reply.products],
        total=reply.total,
        relaxed=reply.relaxed,
        compare_ids=reply.compare_ids,
        notes=reply.notes,
        interpreter=reply.interpreter,
    )
