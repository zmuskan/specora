"""What one message asks for, expressed as changes to the shopping state."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

from app.schemas.state import Constraints, ShoppingState
from app.services.catalogue.taxonomy import BY_CATEGORY

Intent = Literal[
    "search",
    "compare",
    "product_question",
    "guide_question",
    "explain",
    "similar",
    "relax",
    "greeting",
    "thanks",
    "reset",
    "clarify",
]


@dataclass
class Interpretation:
    intent: Intent = "search"
    set_constraints: dict[str, Any] = field(default_factory=dict)
    clear_constraints: list[str] = field(default_factory=list)
    add_preferences: list[str] = field(default_factory=list)
    remove_preferences: list[str] = field(default_factory=list)
    replace_preferences: bool = False
    prioritise: bool = False
    sort_by: str | None = None
    limit: int | None = None
    search_text: str = ""
    kind_words: str = ""  # how the kind was named: "computer table" for a desk
    product_ids: list[str] = field(default_factory=list)
    fields: list[str] = field(default_factory=list)
    cheaper: bool = False  # lower-priced phones were asked for, not only a lower-price-first order
    clarification: str | None = None
    notes: list[str] = field(default_factory=list)
    fresh: bool = False  # forget the earlier state first
    interpreter: str = "rules"
    model_failed: bool = False  # a configured model did not give a usable reading

    def changes_anything(self) -> bool:
        return bool(
            self.set_constraints
            or self.clear_constraints
            or self.add_preferences
            or self.remove_preferences
            or self.sort_by
            or self.limit
            or self.search_text
        )


def _kept_attributes(
    state: ShoppingState, changes: dict[str, Any], attributes: dict[str, str]
) -> dict[str, str]:
    """Moving to another kind of product drops features it cannot have, and keeps the rest."""
    shelves = Constraints(
        kinds=changes.get("kinds", []), categories=changes.get("categories", [])
    ).shelves()
    usable = {k for s in shelves for k in BY_CATEGORY[s].attributes}
    same = set(shelves) & set(state.constraints.shelves())
    kept = {"compatible_with"} if same else set()
    return {k: v for k, v in attributes.items() if k in usable | kept}


def apply(interpretation: Interpretation, state: ShoppingState | None) -> ShoppingState:
    """Change only what the message mentions. The result is validated again by the schema."""
    if state is None or interpretation.fresh or interpretation.intent == "reset":
        state = ShoppingState()
    constraints = state.constraints.model_dump()
    changes = dict(interpretation.set_constraints)
    attributes = dict(constraints["attributes"])
    if "kinds" in changes or "categories" in changes:
        attributes = _kept_attributes(state, changes, attributes)
        constraints.update(kinds=[], categories=[])
    for name in interpretation.clear_constraints:
        if name.startswith("attributes."):
            attributes.pop(name.removeprefix("attributes."), None)
            continue
        constraints[name] = Constraints.model_fields[name].get_default(call_default_factory=True)
    attributes.update(changes.pop("attributes", {}))
    constraints.update(changes)
    constraints["attributes"] = attributes
    # Asking for a brand and excluding it are opposites, so the newest instruction wins.
    for new, old in (("brands_include", "brands_exclude"), ("brands_exclude", "brands_include")):
        if new in interpretation.set_constraints:
            named = {b.lower() for b in interpretation.set_constraints[new]}
            constraints[old] = [b for b in constraints[old] if b.lower() not in named]

    after = Constraints(**constraints)
    moved = after.shelves() != state.constraints.shelves() or after.kinds != state.constraints.kinds
    removed = set(interpretation.remove_preferences)
    kept = (
        []
        if interpretation.replace_preferences
        else [p for p in state.preferences if p not in removed]
    )
    added = interpretation.add_preferences
    preferences = [*added, *kept] if interpretation.prioritise else [*kept, *added]

    sort_by = interpretation.sort_by or state.sort_by
    if added and not interpretation.sort_by:
        sort_by = "recommended"  # a new preference is meaningless under an old fixed sort
    return ShoppingState(
        constraints=after,
        preferences=list(dict.fromkeys(preferences)),
        sort_by=sort_by,
        search_text=interpretation.search_text or ("" if moved else state.search_text),
        kind_words=interpretation.kind_words or ("" if moved else state.kind_words),
        last_results=state.last_results,
    )
