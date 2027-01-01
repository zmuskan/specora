"""Shelves and filters, counted from what the catalogue really holds."""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence

from app.schemas.api import Category, Facet, KindCount, OptionCount
from app.services.catalogue.fields import BY_KEY, Facts
from app.services.catalogue.kinds import BY_KIND
from app.services.catalogue.taxonomy import BY_CATEGORY, CATEGORIES
from app.services.retrieval.service import CatalogueIndex

MAX_OPTIONS = 20
MIN_LISTED = 2  # a filter that one product can pass is not worth a control


def list_categories(index: CatalogueIndex) -> list[Category]:
    """Every shelf with products on it. The picture is the first product of its largest kind."""
    main: dict[str, str] = {}
    for key, _ in index.kinds.most_common():
        main.setdefault(BY_KIND[key].category, key)
    first: dict[str, Facts] = {}
    for product in sorted(index.facts.values(), key=lambda p: (index.browse[p.id], p.id)):
        if product.image_url and main.get(product.category) in (None, product.kind):
            first.setdefault(product.category, product)
    return [
        Category(
            key=shelf.key,
            label=shelf.label,
            group=shelf.group,
            count=index.categories[shelf.key],
            image_url=first[shelf.key].image_url if shelf.key in first else None,
            kinds=[
                KindCount(
                    key=key, label=BY_KIND[key].plural[0].upper() + BY_KIND[key].plural[1:], count=n
                )
                for key, n in index.kinds.most_common()
                if BY_KIND[key].category == shelf.key
            ],
        )
        for shelf in CATEGORIES
        if index.categories[shelf.key]
    ]


def list_facets(products: Sequence[Facts], shelves: Sequence[str]) -> list[Facet]:
    """Filters for the shelves in view. Without a shelf there are none, as few facts are shared."""
    keys = list(
        dict.fromkeys(k for s in shelves if s != "phones" for k in BY_CATEGORY[s].attributes)
    )
    facets = []
    for key in keys:
        field = BY_KEY[key]
        values = [v for p in products if (v := field.value(p)) is not None]
        if len(values) < MIN_LISTED or field.filter in ("", "fits"):
            continue
        numeric = field.filter in ("min", "max")
        if numeric and min(values) == max(values):
            continue
        options = (
            []
            if numeric
            else Counter(field.display(p) for p in products if field.value(p) is not None)
        )
        facets.append(
            Facet(
                key=key,
                label=field.label,
                type=field.filter,
                unit="kg" if field.kind == "mass" else field.unit.strip(),
                listed=len(values),
                total=len(products),
                options=[
                    OptionCount(value=v, count=n)
                    for v, n in (options.most_common(MAX_OPTIONS) if options else [])
                ],
                low=float(min(values)) if numeric else None,
                high=float(max(values)) if numeric else None,
            )
        )
    return facets
