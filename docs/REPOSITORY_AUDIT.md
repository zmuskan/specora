# Repository audit

Audited on 2027-01-01, before any file was changed.

| Item | Value |
|---|---|
| Starting commit | `e8d1a7b6c916d20e14b72346e5e021cfeafb965d` (`main`, identical to `origin/main`) |
| Working tree | Clean |
| Working branch | `feature/specora-shopping-platform`, created from `origin/main` |
| History | 5 commits, previously named "ShopCircle" |

File paths below are the paths at the starting commit. The prototype now lives in `legacy/streamlit_prototype/`.

## Headline findings

1. **The catalogue is not in the repository.** `data/catalogue.xlsx` is git-ignored and was never committed in any revision. Row counts, missing-value rates, duplicates and invalid values therefore **could not be measured**.
2. **The catalogue is fictional, assignment-provided data.** The interpreter prompt calls it "a fictional smartphone catalogue", the README calls it assignment-provided and not for public distribution, and the screenshots show brands such as Aster, Tero, Norva, Orin, Sora, Vela and Luma. There is no real merchant inventory and there are no product photographs.
3. **2 of 14 tests fail without Ollama.** The README's "14 passed" only holds on a machine running Llama 3.2.
4. **The deterministic fallback misreads common requests**, so the prototype gives wrong results whenever Ollama is down (see Known issues).
5. **Performance ranking is broken for the real tier names.** The screenshots show tiers "Balanced" and "Performance"; `PROCESSOR_SCORES` has neither, so those phones score 0.
6. **Generated explanations are never displayed.** The engine fills an `Explanation` column that neither `app.py` nor `src/ui.py` reads.

## Existing architecture

```mermaid
flowchart TD
    U[Shopper] --> APP[app.py: Streamlit UI, cart, compare, session state]
    APP --> REC[recommendation_engine.recommend]
    REC --> INTENT[extract_result_intent: count, sort, priority]
    REC --> INT[ai_query_interpreter]
    INT -->|POST localhost:11434| OLL[Ollama, Llama 3.2]
    INT -.->|on failure| REG[query_parser: regex]
    OLL --> VAL[validate_model_output]
    VAL --> MERGE[merge_context]
    REG --> MERGE
    MERGE --> FIL[filter_products: hard constraints]
    FIL --> RANK[ranking: preference score, sort]
    RANK --> EXP[explanations]
    XLS[(data/catalogue.xlsx)] --> LOAD[data_loader] --> APP
```

One process, no API, no database, no text search. State lives in `st.session_state` and is lost on refresh.

## How each part works

| Question | Finding |
|---|---|
| Catalogue loading | `load_catalogue` opens the workbook, picks the first sheet with `Product ID`, `Product Name`, `Brand`, `Price (INR)`, `Stock Status`, coerces numbers and maps yes/no to nullable booleans. Unparseable values silently become missing. |
| About 500 products? | **Unverified.** Screenshots show "500 smartphones" and a filter log starting at 500. The number is also hard-coded in UI text. |
| Ollama | `POST http://localhost:11434/api/chat`, model `llama3.2`, JSON-schema output, temperature 0, 5 s connect and 35 s read timeout. Any failure falls back to regex. |
| Context merging | `merge_context` accepts a field only if the message contains a related keyword. Removals come only from the model; the fallback always returns none. |
| Hard constraints | `filter_products` applies each as a pandas mask over the full catalogue. Unknown values never pass. Counts before and after are logged. |
| Ranking | Percentile rank × weight × position multiplier (3, 2, 1, 0.75). Camera is deliberately not scored by megapixels. Ties break on lower price. |
| Explanations | Templates over catalogue fields, with a megapixel disclaimer. Not rendered. |
| Comparison | Up to 3 phones, 16 rows, unknown shown as "Not listed". |
| Cart and checkout | Session dictionary of id to quantity. Checkout is clearly labelled as a preview. |

## Data inventory

| Source | Present | Notes |
|---|---|---|
| `data/catalogue.xlsx` | No | Must be supplied by the owner |
| `images/*.png` | Yes, 6 | Screenshots of the prototype, not product images |
| Product images | No | Cards used a drawn phone outline |

Columns the code expects. Real types and missing rates are unknown until the workbook is supplied.

| Kind | Columns |
|---|---|
| Text | Product ID, Product Name, Brand, Stock Status, Processor Tier, Water Resistance, Key Features |
| Number | Price (INR), Storage (GB), RAM (GB), Battery (mAh), Main Camera (MP), Weight (g), Display Refresh (Hz), Warranty (months), Delivery (days) |
| Yes/no | 5G, NFC, Wireless Charging, Dual SIM |
| Optional | Image URL |

Fields named in the brief that the prototype has no column for: processor model, display size, operating system.
The screenshots show that NFC and water resistance are missing for some phones and that `IPX8` occurs.

## Test baseline

`python -m pytest tests` on Python 3.13, no Ollama: **12 passed, 2 failed**, 35% coverage of `src`.

| Failing test | Cause |
|---|---|
| `test_remove_only_budget` | The fallback cannot clear a constraint |
| `test_ram_and_storage_are_distinguished` | The fallback reads "8GB RAM and 256GB storage" as 8 GB storage |

`tests/test_recommendations.py` is empty. Untested: data loading, ranking scores, sorting, explanations, all UI helpers, cart, comparison, `recommend()` end to end.

## Known issues

Each parser row was reproduced by running the code.

| Input or area | Actual behaviour |
|---|---|
| "phone under 180 grams" | Also sets a ₹180 budget |
| "at least 8GB RAM" | Also sets minimum storage to 8 GB |
| "under 25k" | Budget of ₹25 |
| "phone without NFC", "not 5G" | Requires NFC, requires 5G |
| "Only Samsung" | Brand is not supported; asks for clarification |
| "Remove my budget" (fallback) | Budget is kept |
| "at least 5000mAh" | Number ignored |
| `5G: False` filter | Labelled "not required" but excludes every 5G phone |
| Buy now | Opens checkout without adding the chosen phone to the cart |
| Cart | Accepts out-of-stock phones; an unknown price counts as ₹0 |
| Comparison | Repeats the brand, for example "Tero Tero Trail 5G" |
| `.coverage` | Tracked in Git and contains local Windows paths |
| `requirements.txt` | Unpinned; `pytest-cov` is used by the README but not listed |
| README | Says the repository is private and that explanations are presented |

## Dependency analysis

`pandas`, `openpyxl` and `pytest` carry over. `streamlit` and the Ollama HTTP client stay only with the archived prototype. The new system adds FastAPI, SQLAlchemy, Alembic, psycopg, pgvector, ONNX Runtime with a tokenizer for embeddings, and a Next.js frontend.

## Reuse decisions

| Existing | Decision |
|---|---|
| `filter_products` semantics | Keep. Unknown never passes. Port to SQL and check parity against the original |
| `rank_products` formula | Keep, add the missing processor tiers |
| `extract_result_intent` | Port |
| `validate_model_output`, `merge_context` | Keep the ideas, replace keyword gating with explicit operations |
| `fmt_inr`, `COMPARE_ROWS`, explanation templates | Port |
| Streamlit UI | Replace with Next.js |
| All original files | Keep under `legacy/streamlit_prototype/`, outside the runtime |

## Migration plan

Data model and importer, then FastAPI, retrieval, evidence and answers, query understanding, website, evaluation, and deployment files. Each phase is tested before it is committed.

## Risks and unresolved decisions

| Risk | Handling |
|---|---|
| Catalogue missing | Importer built against the documented columns and tested with labelled fixtures. **Import of the real file is blocked until the owner supplies it.** |
| Catalogue must stay private | Never committed; ignored by Git. Publishing its contents on a public site is the owner's decision |
| Fictional products | The site states that it is a demonstration catalogue |
| No text descriptions beyond Key Features | Retrieval quality is measured on Amazon ESCI, kept separate from the shop |
| Hosting needs accounts | Deployment is prepared but not claimed |
