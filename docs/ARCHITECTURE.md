# Architecture

One rule shapes everything: **the application owns product facts, eligibility, ranking limits and the cart. Language understanding only proposes changes to a structured state.**

```mermaid
flowchart LR
    B[Browser] --> W[Next.js site]
    W -->|/api proxy and server rendering| A[FastAPI]
    A --> Q[Query understanding<br/>rules, optional model]
    Q --> S[Shopping state<br/>must-haves, preferences, words]
    S --> F[SQL must-haves<br/>unknown never passes]
    F --> R[Hybrid retrieval<br/>BM25 + pgvector, rank fusion, rerank]
    R --> K[Preference ranking]
    K --> E[Evidence and cited claims]
    E --> V[Validation] --> A
    A --- D[(PostgreSQL + pgvector)]
    M[[Optional model<br/>OpenAI-compatible]] -.-> Q
    M -.-> E
```

## Request path

1. The message is read into a `ShoppingState`: must-haves, preferences in order, sort, and leftover words.
2. Must-haves become SQL. Comparing with NULL is never true, so an unlisted value cannot pass.
3. If words are left, retrieval runs **only among eligible phones**. It can reorder or narrow them, never add one.
4. Phones are ranked by relevance and by the prototype's preference formula.
5. Each explanation is built from catalogue facts, and every sentence cites them. Sentences their citations do not support are removed.

## Backend modules (`backend/app`)

| Module | Responsibility |
|---|---|
| `api/` | HTTP only: parameters, status codes, session cookie, rate limits |
| `schemas/` | Request, response and shopping-state contracts |
| `repositories/products.py` | The only place that decides eligibility |
| `services/ingestion` | Read and validate the workbook, upsert, build documents and embeddings |
| `services/query_understanding` | `rules.py` (default), `model.py` (optional), `interpretation.py` (apply changes to state) |
| `services/retrieval` | BM25, embeddings, fusion, reranking |
| `services/ranking` | Preference scoring |
| `services/rag` | Evidence, claims, validation, providers, Shoppie |
| `services/recommendations` | The pipeline above |
| `services/catalogue` | Display rules, categories, and where a phone stands among the others |
| `services/comparison`, `services/cart` | Comparison rows, cart and checkout preview |
| `evaluation/` | Metrics and the constraint checker |

## Database

| Table | Holds |
|---|---|
| `catalogue_imports` | File name, SHA-256 and validation report of each import |
| `products`, `product_specifications` | Product facts. NULL means not listed |
| `product_documents` | Searchable text with its source record |
| `product_embeddings` | Vectors with model name, version and dimension |
| `search_queries`, `search_events` | Search text and the products shown. No session or user is stored |
| `shopping_sessions`, `cart_items` | Anonymous session, conversation state and cart |

Phones missing from a later import are marked inactive, not deleted.

## Frontend (`frontend`)

Next.js App Router. Pages render on the server from the API. The search state lives in the address, so a results page can be shared, reloaded and stepped back through. Shoppie reads and updates the same state as the filters. TypeScript types are generated from the API's OpenAPI schema (`npm run types`).

Each kind of state has one owner:

| State | Owner | Lasts |
|---|---|---|
| Query, filters, sort, page | The address. `asked` keeps the shopper's own sentence for display | As long as the link |
| Results, counts, filter labels | The API's answer to that address. Never worked out in the browser | One page view |
| Cart | The database, by session cookie. The browser shows the newest answer and ignores one that arrives late | 30 days or until the cookie goes |
| Comparison list | `localStorage`. Opening a comparison link replaces it | Until cleared |
| Shoppie's conversation, and the last search for other pages to return to | `sessionStorage` | The tab |

Shoppie sends the last search with every message, so it always works from the filters on show. If they were changed by hand since its last answer, it says so.

Every reply is checked for the parts a page needs before it is used. A reply that is missing them, is not JSON, or takes too long becomes a plain message with a way to try again, and never an empty or made-up result. Time limits are 15 seconds for a page, 18 for the cart and 30 for Shoppie.

The browser only talks to the site. `/api/*` is forwarded to `BACKEND_URL`, so the cookie is first-party and the API can stay private.

## Security and reliability

- Parameterised SQL, strict schemas, 500-character messages, 64 KB bodies.
- Per-visitor rate limit on search, chat, compare and recommendations.
- Errors return a code, a plain message and a request ID, never a database error.
- HttpOnly, SameSite session cookie. Provider keys stay on the API server and are never logged.
- JSON logs with request ID, latency per stage and candidate counts. They contain paths, not search text.
- If embeddings fail, search uses words only. If the optional model fails, rules answer.

## Choices

- **No LangChain or LangGraph.** The flow is a straight line of plain functions.
- **No approximate vector index.** Exact search is fast for a few thousand vectors and never misses a match under filters. Add HNSW if the catalogue grows to tens of thousands.
- **BM25 in Python**, rebuilt when the catalogue changes. It gives true BM25 ranking. Each API process holds its own copy.
