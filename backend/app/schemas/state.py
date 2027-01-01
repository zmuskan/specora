"""The structured shopping state. This, not the chat transcript, decides which filters are on."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

Preference = Literal["battery", "camera", "performance", "display", "lightweight"]
SortBy = Literal[
    "recommended", "price_low", "price_high", "battery_high", "weight_low", "display_high"
]
Brand = Annotated[str, Field(min_length=1, max_length=80)]


class Constraints(BaseModel):
    """Hard requirements. None means "not asked for". False means "must not have"."""

    model_config = ConfigDict(extra="forbid")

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
    brands_include: list[Brand] = Field(default_factory=list, max_length=20)
    brands_exclude: list[Brand] = Field(default_factory=list, max_length=20)

    @field_validator("in_stock")
    @classmethod
    def _only_true(cls, value: bool | None) -> bool | None:
        return value or None

    def active(self) -> dict[str, object]:
        return {k: v for k, v in self.model_dump().items() if v is not None and v != []}


class ShoppingState(BaseModel):
    model_config = ConfigDict(extra="forbid")

    constraints: Constraints = Field(default_factory=Constraints)
    # In order of importance.
    preferences: list[Preference] = Field(default_factory=list, max_length=5)
    sort_by: SortBy = "recommended"
    # Words left after requirements are taken out. Used for retrieval, never for eligibility.
    search_text: str = Field("", max_length=300)
    # Product IDs from the last answer, so "compare the first two" works.
    last_results: list[Annotated[str, Field(max_length=64)]] = Field(
        default_factory=list, max_length=10
    )

    @field_validator("preferences")
    @classmethod
    def _unique(cls, value: list[Preference]) -> list[Preference]:
        return list(dict.fromkeys(value))
