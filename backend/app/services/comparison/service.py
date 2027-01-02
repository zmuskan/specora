from __future__ import annotations

from sqlalchemy.orm import Session

from app.models import Product
from app.schemas.api import CompareResponse, CompareRow
from app.services.catalogue.fields import NOT_LISTED, fields_for
from app.services.catalogue.presenter import card, grounded
from app.services.rag.claims import comparison_claims
from app.services.rag.evidence import EvidenceSet, document_ids
from app.services.rag.generation import compose


def compare(db: Session, products: list[Product]) -> CompareResponse:
    rows = []
    fields = list(dict.fromkeys(f for p in products for f in fields_for(p)))
    always = ("price", "availability")
    for field in fields:
        values = [field.display(p) for p in products]
        if set(values) == {NOT_LISTED} and field.key not in always and field.attribute:
            continue
        rows.append(
            CompareRow(
                key=field.key, label=field.label, values=values, differs=len(set(values)) > 1
            )
        )
    evidence = EvidenceSet()
    # The table already sets the values side by side, so only what stands out is said again.
    claims = [
        c
        for c in comparison_claims(products, evidence, document_ids(db, products))
        if not c.restates
    ]
    answer = compose("", claims, evidence, None, (), [p.title for p in products])
    return CompareResponse(
        products=[card(p) for p in products], rows=rows, summary=grounded(answer, evidence)
    )
