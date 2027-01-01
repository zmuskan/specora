"""Compare five retrieval systems on the ESCI smartphone benchmark, using the production code.

python -m scripts.prepare_esci --download
python -m scripts.evaluate_retrieval --tune     # train split, chooses weights
python -m scripts.evaluate_retrieval            # test split, writes the report
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from app.core.config import get_settings
from app.evaluation.metrics import (
    bootstrap_interval,
    ndcg_at,
    precision_at,
    recall_at,
    reciprocal_rank_at,
)
from app.services.retrieval.embeddings import get_embedding_provider
from app.services.retrieval.fusion import SEMANTIC_WEIGHT, reciprocal_rank_fusion
from app.services.retrieval.lexical import BM25Index
from app.services.retrieval.reranking import (
    get_cross_encoder,
    rerank_with_cross_encoder,
    rerank_with_features,
)

# NDCG gains follow the ESCI paper. A complement (a case for a phone query) keeps a token gain in
# NDCG only. Recall, precision and MRR count Exact alone, because only Exact is what was asked for.
GAINS = {"E": 1.0, "S": 0.1, "C": 0.01, "I": 0.0}
DEPTH = 100
DATA = Path("../data/esci/smartphone")
LEGACY = Path(__file__).resolve().parents[2] / "legacy" / "streamlit_prototype"


def join(*parts) -> str:
    return ". ".join(str(p) for p in parts if isinstance(p, str) and p.strip())


def overview_of(row) -> str:
    return join(row.product_title, row.product_brand, row.product_color)


def details_of(row) -> str:
    return join(row.product_bullet_point, row.product_description)


def load_vectors(products: pd.DataFrame, provider) -> np.ndarray:
    """Embed once. The cache name carries the model version, so models are never mixed."""
    cache = DATA / f"embeddings-{provider.version.replace(':', '-')}.npy"
    if cache.exists():
        vectors = np.load(cache, allow_pickle=False)
        if len(vectors) == len(products):
            return vectors
    vectors = provider.embed_documents([t[:1500] for t in products["text"]])
    np.save(cache, vectors)
    return vectors


def legacy_ranker(products: pd.DataFrame):
    """The prototype with its rule-based parser. ESCI has no prices or specifications."""
    sys.path.insert(0, str(LEGACY))
    from src.query_parser import parse_query
    from src.ranking import rank_products
    from src.recommendation_engine import filter_products

    frame = pd.DataFrame(
        {
            "Product ID": products["product_id"],
            "Product Name": products["product_title"],
            "Brand": products["product_brand"],
        }
    )

    def rank(query: str) -> list[str]:
        parsed = parse_query(query)
        try:
            eligible, _ = filter_products(frame, parsed["hard"])
        except ValueError:  # a requirement on a column ESCI does not have
            return []
        return rank_products(eligible, parsed["preferences"])["Product ID"].head(DEPTH).tolist()

    return rank


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tune", action="store_true")
    parser.add_argument("--out", type=Path, default=Path("../docs/evaluation/retrieval.json"))
    args = parser.parse_args()

    settings = get_settings()
    judgements = pd.read_parquet(DATA / "judgements.parquet")
    judgements = judgements[judgements["split"] == ("train" if args.tune else "test")]
    products = pd.read_parquet(DATA / "products.parquet")
    products["text"] = [join(overview_of(r), details_of(r)) for r in products.itertuples()]
    ids = products["product_id"].tolist()
    titles = dict(zip(ids, products["product_title"].fillna(""), strict=True))
    texts = dict(zip(ids, products["text"], strict=True))

    # Two documents per product, grouped by product, as the shop indexes its catalogue.
    bm25 = BM25Index(
        (row.product_id, text)
        for row in products.itertuples()
        for text in (overview_of(row), details_of(row))
    )
    if args.tune:
        whole = BM25Index(texts.items())
        overview = BM25Index((r.product_id, overview_of(r)) for r in products.itertuples())
    provider = get_embedding_provider(settings)
    vectors = load_vectors(products, provider)

    queries = []
    for query_id, group in judgements.groupby("query_id", sort=True):
        labels = dict(zip(group["product_id"], group["esci_label"], strict=True))
        text = group["query"].iloc[0]
        queries.append(
            {
                "id": query_id,
                "text": text,
                "gains": {p: GAINS[label] for p, label in labels.items()},
                "exact": {p for p, label in labels.items() if label == "E"},
            }
        )

    timings: dict[str, list[float]] = {}

    def timed(name: str, call):
        start = time.perf_counter()
        result = call()
        timings.setdefault(name, []).append((time.perf_counter() - start) * 1000)
        return result

    for query in queries:
        query["bm25"] = [
            k for k, _ in timed("lexical", lambda q=query: bm25.search(q["text"], DEPTH))
        ]

        def dense(q=query):
            # Exact cosine, the same result as pgvector's exact scan.
            scores = vectors @ provider.embed_query(q["text"])
            return [ids[i] for i in np.argsort(-scores, kind="stable")[:DEPTH]]

        if args.tune:
            query["bm25_one_document"] = [k for k, _ in whole.search(query["text"], DEPTH)]
            query["bm25_title_only"] = [k for k, _ in overview.search(query["text"], DEPTH)]
        query["dense"] = timed("dense", dense)

    def score(rank) -> dict[str, list[float]]:
        rows: dict[str, list[float]] = {}
        for query in queries:
            ranked, exact = rank(query), query["exact"]
            for name, value in {
                "recall@5": recall_at(ranked, exact, 5),
                "recall@10": recall_at(ranked, exact, 10),
                "precision@5": precision_at(ranked, exact, 5),
                "mrr@10": reciprocal_rank_at(ranked, exact, 10),
                "ndcg@10": ndcg_at(ranked, query["gains"], 10),
            }.items():
                rows.setdefault(name, []).append(value)
        return rows

    def hybrid(q, lexical=1.0, semantic=SEMANTIC_WEIGHT):
        return reciprocal_rank_fusion(
            q["bm25"], q["dense"], lexical_weight=lexical, semantic_weight=semantic
        )

    if args.tune:
        for name in ("bm25", "bm25_one_document", "bm25_title_only", "dense"):
            result = score(lambda q, n=name: q[n])
            print(name, {m: round(statistics.mean(v), 4) for m, v in result.items()})
        for semantic in (1.0, 2.0, 3.0, 4.0):
            for weight in (0.0, 0.2, 0.35, 0.5):
                result = score(
                    lambda q, s=semantic, w=weight: [
                        c.key
                        for c in rerank_with_features(
                            q["text"], hybrid(q, 1.0, s), titles.__getitem__, w
                        )
                    ]
                )
                print(
                    f"semantic_weight={semantic} title_weight={weight} "
                    f"ndcg@10={statistics.mean(result['ndcg@10']):.4f} "
                    f"recall@10={statistics.mean(result['recall@10']):.4f}"
                )
        return

    encoder = get_cross_encoder(
        settings.cross_encoder_model, settings.cross_encoder_revision, settings.model_cache_dir
    )
    legacy = legacy_ranker(products)
    systems = {
        "A. Prototype search": lambda q: timed("prototype", lambda: legacy(q["text"])),
        "B. Lexical (BM25)": lambda q: q["bm25"],
        "C. Dense (embeddings)": lambda q: q["dense"],
        "D. Hybrid (RRF)": lambda q: [c.key for c in hybrid(q)],
        "E1. Hybrid + feature reranking": lambda q: [
            c.key
            for c in timed(
                "feature_rerank",
                lambda: rerank_with_features(q["text"], hybrid(q), titles.__getitem__),
            )
        ],
        "E2. Hybrid + cross-encoder": lambda q: [
            c.key
            for c in timed(
                "cross_encoder",
                lambda: rerank_with_cross_encoder(
                    q["text"], hybrid(q), lambda k: texts[k][:1000], encoder
                ),
            )
        ],
    }
    results = {name: score(rank) for name, rank in systems.items()}

    def gap(rows: dict[str, list[float]], other: str) -> list[float]:
        pairs = zip(rows["ndcg@10"], results[other]["ndcg@10"], strict=True)
        return [round(x, 4) for x in bootstrap_interval([a - b for a, b in pairs])]

    report = {
        "dataset": json.loads((DATA / "report.json").read_text()),
        "split": "test",
        "queries": len(queries),
        "corpus_products": len(products),
        "gains": GAINS,
        "relevant_for_recall_precision_mrr": "Exact only",
        "embedding_model": provider.model,
        "embedding_version": provider.version,
        "results": {
            name: {
                **{metric: round(statistics.mean(v), 4) for metric, v in rows.items()},
                "ndcg@10_95ci": [round(x, 4) for x in bootstrap_interval(rows["ndcg@10"])],
                "ndcg@10_minus_bm25_95ci": gap(rows, "B. Lexical (BM25)"),
                "ndcg@10_minus_dense_95ci": gap(rows, "C. Dense (embeddings)"),
            }
            for name, rows in results.items()
        },
        "latency_ms_per_query": {
            name: {
                "median": round(statistics.median(v), 2),
                "p95": round(sorted(v)[int(0.95 * (len(v) - 1))], 2),
            }
            for name, v in timings.items()
        },
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2))
    print(
        json.dumps({k: report[k] for k in ("queries", "results", "latency_ms_per_query")}, indent=2)
    )


if __name__ == "__main__":
    main()
