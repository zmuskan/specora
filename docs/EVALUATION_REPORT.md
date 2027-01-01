# Evaluation report

Measured on 2027-01-01. Raw output: [retrieval.json](evaluation/retrieval.json), [answers.json](evaluation/answers.json).

**In short:** search by meaning helps a lot, and on this benchmark it did best **on its own**. Combining it with word search beat word search alone but did not beat meaning alone. The slower cross-encoder did not help. Must-haves were never broken.

## 1. Retrieval

**Data.** Amazon ESCI, US locale, smartphone queries only: 55 test queries over 4,574 products. Details and exclusions are in [DATASET_CARD.md](DATASET_CARD.md).

**Split.** ESCI's own. The fusion weight and title weight were chosen on the 197 train queries. The test split was used for reporting only.

**Relevance.** NDCG gains: Exact 1.0, Substitute 0.1, Complement 0.01, Irrelevant 0. Recall, precision and MRR count **Exact only**, because a substitute is not what was asked for and a phone case is not a phone.

| System | Recall@5 | Recall@10 | Precision@5 | MRR@10 | NDCG@10 |
|---|---|---|---|---|---|
| A. Prototype search | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| B. Lexical (BM25) | 0.131 | 0.259 | 0.189 | 0.275 | 0.225 |
| **C. Dense (embeddings)** | 0.225 | **0.398** | 0.302 | **0.532** | **0.376** |
| D. Hybrid (rank fusion) | **0.240** | 0.357 | **0.320** | 0.457 | 0.343 |
| E1. Hybrid + feature reranking (used in the shop) | 0.236 | 0.363 | 0.320 | 0.469 | 0.351 |
| E2. Hybrid + cross-encoder | 0.213 | 0.363 | 0.280 | 0.401 | 0.327 |

NDCG@10 difference, 95% bootstrap interval over queries:

| System | Against BM25 | Against dense |
|---|---|---|
| C. Dense | +0.087 to +0.217 | |
| D. Hybrid | +0.063 to +0.175 | −0.066 to −0.005 |
| E1. Hybrid + features | +0.073 to +0.180 | −0.062 to +0.009 |
| E2. Hybrid + cross-encoder | +0.042 to +0.164 | −0.094 to −0.007 |

**Reading this**

- The prototype scores zero because it has no text search: it only filters and ranks by specifications, which ESCI lacks. This shows a missing feature, not a fair contest.
- E1 is not distinguishable from dense alone on 55 queries. The shop keeps the hybrid because it also has to find exact model names and keep working if embeddings fail. That is a design reason, not a benchmark win.
- The cross-encoder took about 609 ms per query against 2 ms for feature reranking, and scored no better. It is off by default.

Median time per query: BM25 3.5 ms, dense 33 ms, feature reranking 1.8 ms, cross-encoder 609 ms (CPU, this machine, varies between runs).

## 2. Must-haves

1,000 random combinations of requirements on the 60 phones of the demonstration catalogue, checked by separate code that does not share the SQL.

| Measure | Result |
|---|---|
| Phones returned | 18,473 |
| Violation rate | 0% |
| Satisfaction rate | 100% |
| Eligible phones missed | 0% |
| Phones with unlisted NFC returned when NFC was required | 0 (20 such phones) |

The random requirements include excluded brands, "must not have" and price ranges. The automated tests repeat this with 500 searches on every run.

## 3. Answers

360 product questions plus 8 specification questions, answered by the **rule-based composer with no language model**.

| Measure | Result |
|---|---|
| Evidence precision, recall | 100%, 100% |
| Citation coverage | 100% of 420 sentences |
| Unsupported sentences | 0% |
| Missing values admitted | 29 of 29 |
| Right guide found for reworded specification questions | 8 of 8 |

Rules that copy catalogue values should score 100%, so this is a correctness check, not evidence about a model. **No faithfulness score for a language model exists, because none was run.**

To test the safety net, each true sentence was corrupted, and validation had to catch it:

| Corruption | Caught |
|---|---|
| Citation removed, citation to nothing, other phone named, praise added, running time added | 420 of 420 each |
| Number changed | 180 of 180 |
| Yes changed to no, no changed to yes | 51 of 51, 49 of 49 |
| True sentences wrongly rejected | 0 |

The patterns were improved after this test first exposed a gap, so these numbers show the known corruptions are covered, not that every possible one is.

## 4. Limitations

- Sections 2 and 3 use a demonstration catalogue of 60 made-up phones. They show that the software follows its rules. They say **nothing about real recommendation accuracy**, and must be rerun once the original catalogue is imported.
- 55 test queries give wide intervals.
- ESCI measures product search in general. It does not show how well Indian shoppers' requests are understood.
- Query understanding is covered by tests of specific phrases, not by a measured accuracy on real requests.

## Reproduce

```bash
cd backend
uv run python -m scripts.prepare_esci --download     # 1.1 GB download from GitHub
uv run python -m scripts.evaluate_retrieval --tune   # train split
uv run python -m scripts.evaluate_retrieval          # test split, writes retrieval.json
uv run python -m scripts.evaluate_answers            # uses the imported catalogue, writes answers.json
```
