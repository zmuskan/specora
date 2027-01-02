"""The structured shopping state. This, not the chat transcript, decides which filters are on."""

from __future__ import annotations

import re
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.services.catalogue.fields import ATTRIBUTES
from app.services.catalogue.kinds import BY_KIND
from app.services.catalogue.taxonomy import BY_CATEGORY

Preference = Literal["battery", "camera", "performance", "display", "lightweight", "compact"]
SortBy = Literal[
    "recommended",
    "price_low",
    "price_high",
    "battery_high",
    "weight_low",
    "display_high",
    "capacity_high",
    "power_high",
    "width_low",
]
Brand = Annotated[str, Field(min_length=1, max_length=80)]
NUMERIC = re.compile(r"(>=|<=)(\d{1,7}(?:\.\d{1,3})?)")
TEXT_VALUE = re.compile(r"[a-z0-9][a-z0-9 .+/()-]{0,59}", re.I)


def check_attribute(key: str, value: str) -> str:
    """One requirement on a category attribute, as text that fits in a web address.

    "yes" or "no" for a feature, ">=40" or "<=60" for a number, "black|white" for a choice.
    """
    field = ATTRIBUTES.get(key)
    if field is None or not field.filter:
        raise ValueError(f"{key} is not something products can be filtered by")
    value = value.strip()
    if field.filter == "flag":
        ok = value in ("yes", "no")
    elif field.filter in ("min", "max"):
        ok = bool(NUMERIC.fullmatch(value))
    else:
        parts = [p.strip() for p in value.split("|")]
        ok = len(parts) <= 12 and all(TEXT_VALUE.fullmatch(p) for p in parts)
        value = "|".join(dict.fromkeys(parts))
    if not ok:
        raise ValueError(f"{value!r} is not a valid requirement for {key}")
    return value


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
    # What kind of product. A kind ("kettle") is narrower than a category ("kitchen-appliances").
    categories: list[str] = Field(default_factory=list, max_length=12)
    kinds: list[str] = Field(default_factory=list, max_length=12)
    attributes: dict[str, str] = Field(default_factory=dict, max_length=12)

    @field_validator("categories")
    @classmethod
    def _known_categories(cls, value: list[str]) -> list[str]:
        if unknown := set(value) - set(BY_CATEGORY):
            raise ValueError(f"unknown category: {sorted(unknown)[0][:40]}")
        return list(dict.fromkeys(value))

    @field_validator("kinds")
    @classmethod
    def _known_kinds(cls, value: list[str]) -> list[str]:
        if unknown := set(value) - set(BY_KIND):
            raise ValueError(f"unknown kind of product: {sorted(unknown)[0][:40]}")
        return list(dict.fromkeys(value))

    @field_validator("attributes")
    @classmethod
    def _valid_attributes(cls, value: dict[str, str]) -> dict[str, str]:
        return {key: check_attribute(key, text) for key, text in value.items()}

    @field_validator("in_stock")
    @classmethod
    def _only_true(cls, value: bool | None) -> bool | None:
        return value or None

    def active(self) -> dict[str, object]:
        return {k: v for k, v in self.model_dump().items() if v is not None and v not in ([], {})}

    def shelves(self) -> list[str]:
        """The categories asked for, directly or through a kind."""
        kinds = [BY_KIND[k].category for k in self.kinds]
        return list(dict.fromkeys(kinds or self.categories))


class ShoppingState(BaseModel):
    model_config = ConfigDict(extra="forbid")

    constraints: Constraints = Field(default_factory=Constraints)
    # In order of importance.
    preferences: list[Preference] = Field(default_factory=list, max_length=6)
    sort_by: SortBy = "recommended"
    # Words left after requirements are taken out. Used for retrieval, never for eligibility.
    search_text: str = Field("", max_length=300)
    # How the shopper named the kind. It orders equal products and never rules one out.
    kind_words: str = Field("", max_length=80)
    # Product IDs from the last answer, so "compare the first two" works.
    last_results: list[Annotated[str, Field(max_length=64)]] = Field(
        default_factory=list, max_length=10
    )

    @field_validator("preferences")
    @classmethod
    def _unique(cls, value: list[Preference]) -> list[Preference]:
        return list(dict.fromkeys(value))
