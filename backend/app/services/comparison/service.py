from __future__ import annotations

from sqlalchemy.orm import Session

from app.models import Product
from app.schemas.api import CompareResponse, CompareRow
from app.services.catalogue.fields import FIELDS
from app.services.catalogue.presenter import card, grounded
from app.services.rag.claims import comparison_claims
from app.services.rag.evidence import EvidenceSet, document_ids
from app.services.rag.generation import compose


def compare(db: Session, products: list[Product]) -> CompareResponse:
    rows = []
    for field in FIELDS:
        values = [field.display(p) for p in products]
        rows.append(
            CompareRow(
                key=field.key, label=field.label, values=values, differs=len(set(values)) > 1
            )
        )
    evidence = EvidenceSet()
    claims = comparison_claims(products, evidence, document_ids(db, products))
    answer = compose("", claims, evidence, None, (), [p.title for p in products])
    return CompareResponse(
        products=[card(p) for p in products], rows=rows, summary=grounded(answer, evidence)
    )
