import pytest
from sqlalchemy import delete, select

from app.evaluation.metrics import ndcg_at, precision_at, recall_at, reciprocal_rank_at
from app.models import Product, ProductEmbedding
from app.services.retrieval import service
from app.services.retrieval.embeddings import EmbeddingUnavailable, OnnxEmbeddingProvider
from app.services.retrieval.fusion import RRF_K, reciprocal_rank_fusion
from app.services.retrieval.lexical import BM25Index, title_coverage, tokenize
from app.services.retrieval.service import retrieve


@pytest.fixture
def everything(db):
    return list(db.scalars(select(Product.id).where(Product.is_active)))


@pytest.fixture
def titles(db):
    return dict(db.execute(select(Product.id, Product.title)).all())


def test_tokens_treat_unit_spacing_and_synonyms_alike():
    assert tokenize("8GB Smartphones") == tokenize("8 gb phone")


def test_bm25_prefers_rare_words_and_keeps_the_best_document_per_product():
    index = BM25Index([("a", "phone phone"), ("a", "rugged phone"), ("b", "phone slim")])
    results = index.search("rugged phone", 10)
    assert [key for key, _ in results] == ["a", "b"]
    assert index.search("zebra", 10) == []
    assert index.search("rugged phone", 10, allowed={"b"})[0][0] == "b"


def test_fusion_uses_ranks_removes_duplicates_and_keeps_provenance():
    fused = reciprocal_rank_fusion(["a", "b", "a"], ["b", "c"], semantic_weight=1.0)
    assert [c.key for c in fused] == ["b", "a", "c"]
    assert (fused[0].lexical_rank, fused[0].semantic_rank) == (2, 1)
    assert fused[0].fusion_score == pytest.approx(1 / (RRF_K + 2) + 1 / (RRF_K + 1))
    assert fused[2].lexical_rank is None


def test_title_coverage_ignores_generic_words():
    assert title_coverage("cedar pro phone", "Cedar Pro 5G") == 1.0
    assert title_coverage("phone", "Cedar Pro 5G") == 0.0


def test_exact_model_name_returns_only_that_phone(db, settings, everything, titles):
    result = retrieve(db, settings, "cedar pro 5g", everything)
    assert result.mode == "title"
    assert [titles[c.key] for c in result.candidates] == ["Cedar Pro 5G"]


def test_meaning_finds_phones_without_shared_words(db, settings, everything, titles):
    result = retrieve(db, settings, "trekking mountaineering construction site", everything)
    assert result.mode == "hybrid"
    assert all(c.lexical_rank is None for c in result.candidates)
    assert "Trail" in titles[result.candidates[0].key]
    assert any("exact words" in note for note in result.notes)


def test_hybrid_candidates_are_unique_and_traceable(db, settings, everything):
    result = retrieve(db, settings, "night photography telephoto", everything)
    keys = [c.key for c in result.candidates]
    assert len(keys) == len(set(keys)) > 0
    assert result.candidates[0].lexical_rank and result.candidates[0].semantic_rank


def test_retrieval_never_leaves_the_eligible_set(db, settings, everything):
    allowed = everything[:7]
    result = retrieve(db, settings, "gaming phone", allowed)
    assert {c.key for c in result.candidates} <= set(allowed)
    assert retrieve(db, settings, "gaming phone", []).candidates == []


def test_missing_embeddings_leave_lexical_search_working(db, settings, everything):
    db.execute(delete(ProductEmbedding))
    result = retrieve(db, settings, "night photography", everything)
    assert result.mode == "lexical"
    assert result.candidates


def test_vectors_from_another_model_are_ignored(db, settings, everything):
    for row in db.scalars(select(ProductEmbedding)):
        row.embedding_version = "someone-else"
    db.flush()
    assert retrieve(db, settings, "night photography", everything).mode == "lexical"


def test_model_failure_falls_back_to_words(db, settings, everything, monkeypatch):
    class Broken(OnnxEmbeddingProvider):
        def embed_query(self, text):
            raise EmbeddingUnavailable("no model")

    broken = Broken("m", "r" * 12, ".")
    monkeypatch.setattr(service, "get_embedding_provider", lambda _: broken)
    result = retrieve(db, settings, "night photography", everything)
    assert result.mode == "lexical" and result.candidates and result.notes


def test_metrics_match_hand_calculation():
    ranked, relevant = ["x", "a", "b", "y"], {"a", "b", "c"}
    assert precision_at(ranked, relevant, 2) == 0.5
    assert recall_at(ranked, relevant, 4) == pytest.approx(2 / 3)
    assert reciprocal_rank_at(ranked, relevant, 10) == 0.5
    assert ndcg_at(["a", "b"], {"a": 1.0, "b": 0.1}, 10) == 1.0
    assert ndcg_at(["b", "a"], {"a": 1.0, "b": 0.1}, 10) < 1.0
