# Evaluation report

Measured on 2027-01-01. Raw output: [catalogue.json](evaluation/catalogue.json), [retrieval.json](evaluation/retrieval.json), [answers.json](evaluation/answers.json).

**In short:** requirements, sorting and citations were right in every check. Search relevance is moderate. Hybrid search scored highest on the shop's own catalogue, and embeddings alone scored highest on the older phone benchmark. Understanding the request first gives the shop its filters, but did not raise the relevance score.

## 1. The real catalogue, by category

All 24,187 products in 27 categories.

### Search relevance

**Queries and answers.** The dataset has no judged searches, so they come from the sellers' own hidden search keywords. A keyword carried by 3 to 60 products, mostly in one category, becomes a query, and those products are its right answers. The shop never indexes these keywords. This gives 423 queries, at most 20 a category. Running it again gives the same numbers.

**Read the scores as comparisons only.** Sellers did not tag every product that fits, so many correct results count as wrong. "2 seater sofa" is one example.

| System | Recall@10 | MRR@10 | NDCG@10 (95% interval) | Results from the right category |
|---|---|---|---|---|
| Keywords (BM25) | 0.274 | 0.272 | 0.250 (0.218 to 0.282) | 77.0% |
| Meaning (embeddings) | 0.288 | 0.279 | 0.253 (0.222 to 0.286) | 77.9% |
| Hybrid | 0.299 | 0.301 | 0.271 (0.239 to 0.305) | 79.7% |
| Hybrid, reranked | 0.304 | 0.307 | 0.276 (0.244 to 0.311) | 80.1% |
| **The shop**: request understood first, then hybrid | 0.274 | 0.294 | 0.256 (0.225 to 0.288) | 76.5% |

- Hybrid with reranking scored highest, but the intervals overlap.
- The shop scored lower than plain hybrid search. It treats a named kind of product as a must-have, so a "computer table" search shows only desks, while sellers tagged other things too. That strictness is deliberate, and here it costs a little.
- A search took 74 ms at the median and 247 ms at the 95th percentile on this machine.

### By category

NDCG@10 for four systems, then the shop's other scores and its requirement check.

| Category | Queries | Keywords | Meaning | Hybrid, reranked | Shop | Shop recall@10 | Shop MRR@10 | Right category | Returned under random requirements | Broken |
|---|---|---|---|---|---|---|---|---|---|---|
| Bedding, bath and curtains | 20 | 0.13 | 0.13 | 0.17 | 0.13 | 0.04 | 0.17 | 78% | 4,658 | 0 |
| Beds and mattresses | 20 | 0.18 | 0.12 | 0.19 | 0.20 | 0.20 | 0.23 | 73% | 5,961 | 0 |
| Cables, chargers and batteries | 20 | 0.17 | 0.23 | 0.23 | 0.18 | 0.22 | 0.25 | 72% | 3,676 | 0 |
| Camera gear | 8 | 0.24 | 0.46 | 0.44 | 0.39 | 0.49 | 0.56 | 88% | 502 | 0 |
| Car accessories | 11 | 0.35 | 0.38 | 0.39 | 0.38 | 0.42 | 0.38 | 71% | 1,641 | 0 |
| Computer accessories | 20 | 0.29 | 0.47 | 0.47 | 0.35 | 0.46 | 0.35 | 84% | 3,622 | 0 |
| Cookware and tableware | 20 | 0.23 | 0.25 | 0.27 | 0.21 | 0.26 | 0.18 | 78% | 2,789 | 0 |
| Decor | 20 | 0.28 | 0.22 | 0.28 | 0.23 | 0.17 | 0.23 | 83% | 8,027 | 0 |
| Sports and fitness | 20 | 0.23 | 0.21 | 0.21 | 0.27 | 0.27 | 0.31 | 92% | 2,311 | 0 |
| Headphones | 4 | 0.11 | 0.00 | 0.10 | 0.00 | 0.00 | 0.00 | 55% | 496 | 0 |
| Home appliances | 20 | 0.70 | 0.66 | 0.68 | 0.63 | 0.73 | 0.66 | 84% | 1,981 | 0 |
| Tools and hardware | 20 | 0.12 | 0.18 | 0.14 | 0.13 | 0.18 | 0.14 | 76% | 8,627 | 0 |
| Kitchen appliances | 11 | 0.40 | 0.39 | 0.41 | 0.44 | 0.55 | 0.42 | 76% | 1,042 | 0 |
| Lighting | 20 | 0.13 | 0.12 | 0.18 | 0.16 | 0.19 | 0.16 | 64% | 10,014 | 0 |
| Luggage and bags | 20 | 0.10 | 0.04 | 0.07 | 0.09 | 0.11 | 0.12 | 83% | 2,499 | 0 |
| Office and stationery | 20 | 0.37 | 0.40 | 0.40 | 0.34 | 0.43 | 0.36 | 85% | 5,975 | 0 |
| Garden and outdoor | 12 | 0.37 | 0.40 | 0.37 | 0.47 | 0.52 | 0.51 | 60% | 985 | 0 |
| Pet supplies | 8 | 0.14 | 0.26 | 0.28 | 0.39 | 0.39 | 0.69 | 81% | 1,257 | 0 |
| Phone cases and protectors | 20 | 0.30 | 0.31 | 0.39 | 0.18 | 0.17 | 0.21 | 86% | 27,822 | 0 |
| Rugs and mats | 20 | 0.22 | 0.05 | 0.12 | 0.13 | 0.16 | 0.11 | 32% | 5,601 | 0 |
| Sofas and chairs | 20 | 0.31 | 0.15 | 0.20 | 0.20 | 0.21 | 0.20 | 73% | 28,444 | 0 |
| Home security | 2 | 0.00 | 0.00 | 0.00 | 0.06 | 0.12 | 0.05 | 55% | 614 | 0 |
| Speakers and audio | 6 | 0.46 | 0.59 | 0.65 | 0.53 | 0.59 | 0.57 | 88% | 1,266 | 0 |
| Storage and organisation | 20 | 0.06 | 0.09 | 0.09 | 0.12 | 0.11 | 0.20 | 77% | 4,061 | 0 |
| Tables and desks | 20 | 0.15 | 0.18 | 0.18 | 0.24 | 0.11 | 0.35 | 94% | 8,384 | 0 |
| Toys and baby | 11 | 0.58 | 0.67 | 0.63 | 0.64 | 0.63 | 0.64 | 53% | 297 | 0 |
| TV mounts and accessories | 10 | 0.07 | 0.11 | 0.13 | 0.16 | 0.07 | 0.43 | 95% | 774 | 0 |

Headphones, speakers, smart home, cameras and pets have fewer than 10 queries each, so their scores mean little. Rugs are weak because most of their keywords are bare sizes or colours, such as "8'x 10'" or "denim blue", which fit other products too. Phone cases score lower in the shop because it insists on the named phone or kind, while sellers tagged loosely.

### Requirements, sorting and conversation

| Check | Result |
|---|---|
| Random combinations of requirements | 1,080 searches, 143,326 products returned |
| Products that broke a requirement | 0 |
| Products that met every requirement but were missing | 0 |
| Sort orders right, unknown values last | 216 of 216 |
| Conversation turns that left the right requirements in place | 21 of 21, in 7 conversations |

Requirements are checked by separate code that does not share the SQL. The conversations were written for this project and were used while fixing faults, so they show the known cases work, not how often a stranger's wording would.

### Answers

Questions about one listed and one unlisted fact of up to 15 products a category, answered by the rules with **no language model**.

| Check | Result |
|---|---|
| Listed values answered with the stored value | 298 of 298 |
| Unlisted values: said to be not listed | 326 of 350 |
| Unlisted values: answered by quoting the listing's own sentence | 24 of 350 |
| Statements with a citation, and citing the right product | 648 and 648 of 648 |
| Corrupted statements caught: citation removed, number changed, other product named, praise added | 648 of 648, 526 of 526, 648 of 648, 648 of 648 |

These show the answer matches what was stored. They don't show that the listing itself was right, or that a specification was always read correctly from it.

## 2. Phone searches from Amazon ESCI

**Data.** Amazon ESCI, US locale, smartphone queries only: 55 test queries over 4,574 products. Details and exclusions are in [DATASET_CARD.md](DATASET_CARD.md).

**Split.** ESCI's own. The fusion weight and title weight were chosen on the 197 train queries. The test split was used for reporting only.

**Relevance.** NDCG gains: Exact 1.0, Substitute 0.1, Complement 0.01, Irrelevant 0. Recall, precision and MRR count **Exact only**, because a substitute is not what was asked for and a phone case is not a phone.

| System | Recall@5 | Recall@10 | Precision@5 | MRR@10 | NDCG@10 |
|---|---|---|---|---|---|
| A. Prototype search | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| B. Lexical (BM25) | 0.131 | 0.265 | 0.189 | 0.275 | 0.229 |
| **C. Dense (embeddings)** | 0.225 | 0.398 | 0.302 | 0.532 | 0.376 |
| D. Hybrid (rank fusion) | 0.240 | 0.358 | 0.320 | 0.457 | 0.344 |
| E1. Hybrid + feature reranking (used in the shop) | 0.236 | 0.364 | 0.320 | 0.469 | 0.352 |
| E2. Hybrid + cross-encoder | 0.213 | 0.362 | 0.280 | 0.401 | 0.327 |

NDCG@10 difference, 95% bootstrap interval over queries:

| System | Against BM25 | Against dense |
|---|---|---|
| C. Dense | +0.084 to +0.212 |  |
| D. Hybrid | +0.061 to +0.170 | −0.066 to −0.004 |
| E1. Hybrid + features | +0.071 to +0.176 | −0.061 to +0.010 |
| E2. Hybrid + cross-encoder | +0.040 to +0.161 | −0.094 to −0.007 |

**Reading this**

- The prototype scores zero because it has no text search: it only filters and ranks by specifications, which ESCI lacks. This shows a missing feature, not a fair contest.
- E1 is not distinguishable from dense alone on 55 queries. The shop keeps the hybrid because it also has to find exact model names and keep working if embeddings fail. That is a design reason, not a benchmark win.
- The cross-encoder took about 1177 ms per query against 2 ms for feature reranking, and scored no better. It is off by default.

Median time per query: BM25 3.9 ms, dense 22 ms, feature reranking 2.0 ms, cross-encoder 1177 ms (CPU, this machine, varies between runs). Repeated after word search began treating singular and plural as the same word.

## 3. The phone rules, on made-up phones

The phone-specific rules (5G, RAM, water resistance) have no real phones to run on, so they are tested on 60 made-up ones.

### Must-haves

1,000 random combinations of requirements on the 60 phones of the demonstration catalogue, checked by separate code that does not share the SQL.

| Measure | Result |
|---|---|
| Phones returned | 18,473 |
| Violation rate | 0% |
| Satisfaction rate | 100% |
| Eligible phones missed | 0% |
| Phones with unlisted NFC returned when NFC was required | 0 (20 such phones) |

The random requirements include excluded brands, "must not have" and price ranges. The automated tests repeat this with 500 searches on every run.

### Answers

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

- There are no judged searches for this catalogue. Seller keywords are an imperfect stand-in, and no shopper has rated the results.
- Requirements are checked against stored values. If a value was read wrongly from a listing, the check cannot see it.
- About one product in 25 was found on the wrong shelf in a check by eye, before the patterns found were fixed.
- Budget searches, price sorting and cheaper alternatives **cannot be evaluated on real products**, because none has a price.
- ESCI measures US phone searches: 55 queries, with wide intervals.
- The optional language model has never been run, so no score for it exists.

## Reproduce

```bash
cd backend
uv run python -m scripts.import_abo ../data/abo --download   # the full catalogue
uv run python -m scripts.evaluate_catalogue                  # writes catalogue.json

uv run python -m scripts.prepare_esci --download             # 1.1 GB from GitHub
uv run python -m scripts.evaluate_retrieval --tune           # train split
uv run python -m scripts.evaluate_retrieval                  # test split, writes retrieval.json

# The phone rules need a separate database that holds only the made-up phones.
DATABASE_URL=... uv run python -m scripts.evaluate_answers   # writes answers.json
```
