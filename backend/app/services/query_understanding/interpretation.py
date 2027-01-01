"""What one message asks for, expressed as changes to the shopping state."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

from app.schemas.state import Constraints, ShoppingState

Intent = Literal[
    "search",
    "compare",
    "product_question",
    "guide_question",
    "explain",
    "similar",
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


def apply(interpretation: Interpretation, state: ShoppingState | None) -> ShoppingState:
    """Change only what the message mentions. The result is validated again by the schema."""
    if state is None or interpretation.fresh or interpretation.intent == "reset":
        state = ShoppingState()
    constraints = state.constraints.model_dump()
    for name in interpretation.clear_constraints:
        constraints[name] = Constraints.model_fields[name].get_default(call_default_factory=True)
    constraints.update(interpretation.set_constraints)
    # Asking for a brand and excluding it are opposites, so the newest instruction wins.
    for new, old in (("brands_include", "brands_exclude"), ("brands_exclude", "brands_include")):
        if new in interpretation.set_constraints:
            named = {b.lower() for b in interpretation.set_constraints[new]}
            constraints[old] = [b for b in constraints[old] if b.lower() not in named]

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
        constraints=Constraints(**constraints),
        preferences=list(dict.fromkeys(preferences)),
        sort_by=sort_by,
        search_text=interpretation.search_text or state.search_text,
        last_results=state.last_results,
    )
