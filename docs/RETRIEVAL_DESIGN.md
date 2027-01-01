# Retrieval design

## Documents

| Type | Content | Chunking |
|---|---|---|
| `overview` | Brand, title and the listing's own description | Split by sentence above 120 words. Each part repeats the title |
| `specifications` | One line of listed specifications | Never split |
| `guide` | What a specification means, written for Specora | One per guide. Not linked to a product |

Every document stores its source and source record.

Sellers' hidden search keywords are **not** indexed. They are kept aside to measure search.

## Reading the request by category

"Walnut desk under 120 cm wide" becomes kind: desk, width at most 120 cm, and the word "walnut". Each category knows its own specifications, so "under 60 cm" is a width for a desk and "8 hours" is battery time for a speaker. Words that name a kind are also remembered as written ("computer table" for a desk). They order equal products by title and never exclude one.

If a requirement can't be checked because nothing lists it, such as a budget here, the shop says so and offers the results without it.

## Stages

1. **Must-haves in SQL.** Produces the eligible set.
2. **Lexical.** BM25 (k1 1.2, b 0.75). "8GB" equals "8 GB", "smartphone" equals "phone", and singular equals plural. A product scores as its best document.
3. **Semantic.** `BAAI/bge-small-en-v1.5`, 384 dimensions, pinned revision, run with ONNX Runtime on the CPU. Exact cosine search in pgvector.
4. **Fusion.** Weighted reciprocal rank fusion: `1/(60+lexical rank) + 3/(60+semantic rank)`. Raw scores are never added. Keyed by product, so duplicates merge.
5. **Reranking.** 80% fused score, 20% share of the query's words found in the title. A cross-encoder can be switched on with `RERANKER=cross_encoder`.

Two rules sit around these:

- If the words fully match a product's title, only the products named are shown.
- A product found only by meaning is kept if its similarity is within 0.05 of the best. Otherwise every eligible product would "match" every query.

Each result returns its lexical rank, semantic rank, fusion score, rerank score and matched words.

## Embedding versions

Queries only read vectors with the configured model **and** version (revision plus preprocessing). Changing the model and running `python -m scripts.build_embeddings` adds new vectors, and until then search uses words only. Reruns embed only documents whose text changed.

Running the model needs no GPU. The model is about 130 MB, and the API container used 88 MB of memory right after the tests on this machine. Allow more, because memory grows with load.

## Ranking phones

Without search words, the order is the prototype's: preference score, then lower price. The preference score is percentile rank × weight × position. Tests check parity with the original code. One difference is deliberate: in "Best match", phones listed as out of stock come after the rest, so the first suggestion is one a shopper could choose.

With words and preferences, the score is 60% relevance and 40% preference. Camera megapixels never affect the order, because they do not show photo quality.

## What was tuned

The semantic weight (3) and title weight (0.2) were chosen on ESCI's train split. The 0.05 margin and the 60/40 blend are judgement calls and have not been tuned. See [EVALUATION_REPORT.md](EVALUATION_REPORT.md).
