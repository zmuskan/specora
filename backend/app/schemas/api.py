"""Request and response contracts. Only what a screen needs is returned."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.schemas.state import ShoppingState

ProductId = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9._-]{1,64}$")]
Message = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
MAX_QUANTITY = 10


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ErrorResponse(BaseModel):
    error: str
    message: str
    request_id: str


class SpecValue(BaseModel):
    key: str
    label: str
    value: str
    listed: bool


class ProductCard(BaseModel):
    id: str
    title: str
    brand: str
    price: float | None
    price_display: str
    availability: Literal["in_stock", "out_of_stock", "unknown"]
    image_url: str | None
    lead_feature: str | None  # the first of the catalogue's key features
    highlights: list[SpecValue]


class EvidenceItem(BaseModel):
    id: str
    product_id: str | None
    product_name: str | None
    field: str
    label: str
    value: str
    source: str
    source_record: str
    document_id: int | None


class ClaimItem(BaseModel):
    text: str
    evidence: list[str]


class GroundedAnswer(BaseModel):
    text: str
    claims: list[ClaimItem]
    evidence: list[EvidenceItem]
    generated_by: str


class ProductDetail(ProductCard):
    description: str | None
    specifications: list[SpecValue]
    other_attributes: dict[str, str]
    source: str
    source_record: str
    strengths: list[str]  # where it stands among the other listed phones
    considerations: list[str]  # where it trails them, and what is not listed
    related: list[ProductCard]


class ProductPage(BaseModel):
    items: list[ProductCard]
    total: int
    page: int
    page_size: int


class FilterStepItem(BaseModel):
    key: str
    label: str
    before: int
    after: int
    removed: int
    unknown: int


class RetrievalTrace(BaseModel):
    lexical_rank: int | None
    semantic_rank: int | None
    fusion_score: float
    rerank_score: float
    matched_words: list[str]


class RecommendedProduct(BaseModel):
    product: ProductCard
    answer: GroundedAnswer
    ranking_score: float
    preference_score: float
    retrieval: RetrievalTrace | None


class SearchResponse(BaseModel):
    status: Literal["success", "no_results", "clarification"]
    message: str
    state: ShoppingState
    filters: list[FilterStepItem]
    catalogue_size: int
    total: int
    page: int
    page_size: int
    items: list[RecommendedProduct]
    retrieval_mode: str
    notes: list[str]
    clarification: str | None = None
    interpreter: str = "rules"


class SearchRequest(Strict):
    query: str = Field("", max_length=500)
    state: ShoppingState | None = None
    page: int = Field(1, ge=1, le=500)
    page_size: int = Field(12, ge=1, le=48)


class RecommendationRequest(Strict):
    query: str = Field("", max_length=500)
    state: ShoppingState | None = None
    limit: int = Field(5, ge=1, le=20)


class ChatRequest(Strict):
    message: Message
    # The filters now on screen. Without it, the saved conversation state is used.
    state: ShoppingState | None = None


class ChatResponse(BaseModel):
    intent: str
    reply: GroundedAnswer
    state: ShoppingState
    products: list[ProductCard]
    total: int | None
    compare_ids: list[str]
    notes: list[str]
    interpreter: str


class CompareRequest(Strict):
    product_ids: list[ProductId] = Field(min_length=2, max_length=3)


class CompareRow(BaseModel):
    key: str
    label: str
    values: list[str]
    differs: bool


class CompareResponse(BaseModel):
    products: list[ProductCard]
    rows: list[CompareRow]
    summary: GroundedAnswer


class CartAdd(Strict):
    product_id: ProductId
    quantity: int = Field(1, ge=1, le=MAX_QUANTITY)


class CartUpdate(Strict):
    quantity: int = Field(ge=1, le=MAX_QUANTITY)


class CartLine(BaseModel):
    id: int
    product: ProductCard
    quantity: int
    line_total: float | None
    line_total_display: str
    purchasable: bool
    problem: str | None


class Cart(BaseModel):
    items: list[CartLine]
    item_count: int
    subtotal: float
    subtotal_display: str


class CheckoutPreview(BaseModel):
    is_preview: Literal[True] = True
    notice: str
    cart: Cart


class Category(BaseModel):
    key: str
    title: str
    description: str
    count: int
    constraints: dict[str, object]


class BrandCount(BaseModel):
    name: str
    count: int


class FilterOptions(BaseModel):
    brands: list[BrandCount]
    price_min: float | None
    price_max: float | None
    ram_gb: list[int]
    storage_gb: list[int]
    water_ratings: list[str]
    total: int


class CatalogueInfo(BaseModel):
    source: str | None
    is_demonstration: bool  # made-up sample phones, not the owner's catalogue
    products: int


class Health(BaseModel):
    status: Literal["ok", "degraded"]
    database: bool
    catalogue: CatalogueInfo
    dense_retrieval: bool
    generation_provider: bool
