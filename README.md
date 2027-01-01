# Specora

A smartphone shop that understands requests written in plain language, checks every must-have against the catalogue, and shows where each statement comes from.

> Language understanding reads the request and explains the evidence. The application owns product facts, eligibility, ranking limits and the cart.

![Specora home page](docs/images/home.png)

![The camera move, at the glass of one lens](docs/images/close-up.png)

![Search results for "5G phone under ₹35,000 with good battery"](docs/images/search.png)

*The phones shown are 60 made-up sample records, and the bar at the top of every page says so. The original catalogue is private and is not in this repository.*

## Status

| | |
|---|---|
| Working and tested | Catalogue import, filters, lexical, semantic and hybrid search, cited answers, Shoppie, comparison, cart, checkout preview, phone and desktop layouts, containers |
| Waiting for a file | Importing the real `catalogue.xlsx`. It was not available, so the shop runs on a labelled demonstration catalogue |
| Not evaluated | The optional language model. It is tested with simulated responses only |
| Not done | Public hosting. Orders and payments are not part of this project |

## Features

- **An opening picture you can explore.** A dark studio with the search on it. Drag, swipe or use the buttons to move the camera from the whole phone to the glass of one lens. Every frame is an original 3D render, labelled as an illustration.
- **Search by sentence.** "5G phone under ₹30,000 with 8GB RAM" becomes filters you can see, change and remove.
- **Strict must-haves.** A phone with an unlisted value never passes, and the page shows how many each requirement removed.
- **Shoppie.** A guide that remembers earlier requirements: "only Cedar", "now prioritise battery", "remove my budget". It answers "which one has the better battery?" about the phones on show, suggests alternatives to a phone, and says so when you have changed the filters since its last answer.
- **Sources.** Every product statement cites a catalogue record. Missing values are shown as "Not listed", never as "No".
- **Browsing.** A Discover menu of needs and brands, short lists, filters, sorting, recently viewed phones and similarly priced phones. Product pages show where a phone is ahead of the others and what is worth checking, as plain counts of listed values.
- **Comparison** of up to three phones, a **cart** that survives a reload, and a **checkout preview** that places no order.
- **Plain failures.** If the API is down, slow, empty or sends something unreadable, each page says so and offers to try again. Nothing stands in for a real result.

| Shoppie | Comparison |
|---|---|
| ![Shoppie narrowing the results](docs/images/shoppie.png) | ![Three phones compared](docs/images/compare.png) |

| Product | Checkout preview |
|---|---|
| ![Product page](docs/images/product.png) | ![Checkout preview](docs/images/checkout.png) |

| Home on a phone | Product | Comparison |
|---|---|---|
| ![Home](docs/images/phone-home.png) | ![Product](docs/images/phone-product.png) | ![Comparison](docs/images/phone-compare.png) |

## How it works

```mermaid
flowchart LR
    A[Plain-language request] --> B[Must-haves and preferences]
    B --> C[SQL eligibility]
    C --> D[Hybrid search]
    D --> E[Ranking]
    E --> F[Cited explanation]
    F --> G[Shop]
```

- **Retrieval.** BM25 and BGE-small embeddings in pgvector, joined by reciprocal rank fusion, then reranked. Runs only among eligible phones. [Design](docs/RETRIEVAL_DESIGN.md)
- **Evidence-grounded answers.** Sentences are built from catalogue facts and checked against their citations. A language model is optional, and its answer is discarded if any sentence fails the check. [Design](docs/RAG_DESIGN.md)
- **Recommendations.** The original prototype's preference formula: percentile rank × weight × position, ties going to the lower price. Out-of-stock phones come last. Megapixels never count as photo quality.

More in [Architecture](docs/ARCHITECTURE.md).

**Stack:** Next.js, React, TypeScript and Tailwind CSS. FastAPI, Pydantic, SQLAlchemy and Alembic. PostgreSQL with pgvector. ONNX Runtime. No Ollama and no required API key.

## Run locally

With Docker:

```bash
cp ~/path/to/catalogue.xlsx data/
echo "POSTGRES_PASSWORD=$(openssl rand -hex 24)" > .env
docker compose up -d --build --wait
docker compose run --rm api python -m scripts.import_catalogue /data/catalogue.xlsx
```

Without Docker you need Python 3.12+, [uv](https://docs.astral.sh/uv/), Node 20.9+ and PostgreSQL 16 with pgvector. Create the database and role once, as a PostgreSQL administrator:

```bash
psql -c "CREATE ROLE specora LOGIN PASSWORD 'specora'" -c "CREATE DATABASE specora OWNER specora" -c "CREATE DATABASE specora_test OWNER specora"
psql -d specora -c "CREATE EXTENSION vector" && psql -d specora_test -c "CREATE EXTENSION vector"
```

API, in one terminal:

```bash
cd backend
uv sync
uv run alembic upgrade head
uv run python -m scripts.inspect_catalogue     # measures data/catalogue.xlsx, writes nothing
uv run python -m scripts.import_catalogue      # downloads the 130 MB embedding model the first time
uv run uvicorn app.main:app --port 8000
```

Site, in another:

```bash
cd frontend
npm ci
npm run dev                                    # http://localhost:3000
```

**No catalogue?** Use the demonstration catalogue instead of the two catalogue commands. Every page then says the phones are samples. Importing the real workbook later replaces them:

```bash
uv run python -m scripts.create_demo_catalogue
uv run python -m scripts.import_catalogue ../data/demo-catalogue.xlsx --source demonstration
```

Settings have working local defaults. They are listed in `backend/.env.example`, `frontend/.env.example` and [Deployment](docs/DEPLOYMENT.md#settings).

## Tests

```bash
cd backend && uv run pytest && uv run ruff check .
cd frontend && npm run lint && npm run typecheck && npm test && npm run build
cd frontend && npx playwright install chromium && npm run e2e
```

The end-to-end tests need the API running with the demonstration catalogue and `RATE_LIMIT_PER_MINUTE=5000`.

| Suite | Last result (2027-01-01) |
|---|---|
| Backend | 163 passed |
| Frontend unit | 41 passed |
| End to end, desktop and phone: a whole visit checked against the API, every main control, five kinds of backend failure, the opening picture by button, key, mouse and swipe, accessibility, and page widths from 360 to 1440 px | 77 passed, 5 skipped (each needs a keyboard, a mouse or a touch screen that the device lacks) |

## Measured results

| Search on 55 Amazon ESCI phone queries | NDCG@10 | MRR@10 |
|---|---|---|
| Prototype (no text search) | 0.000 | 0.000 |
| BM25 | 0.225 | 0.275 |
| Embeddings only | **0.376** | **0.532** |
| Hybrid with reranking, used in the shop | 0.351 | 0.469 |

Embeddings alone scored highest. The difference from the shop's hybrid is within the margin of error, and the hybrid is kept for exact model names and for when embeddings are unavailable.

Across 1,000 random searches of the demonstration catalogue, no must-have was broken. See the [Evaluation report](docs/EVALUATION_REPORT.md) for methods and limits.

## API

Interactive documentation is at `/api/docs` on the API.

| Method and path | Purpose |
|---|---|
| `GET /api/health`, `/catalogue` | Status, and what is imported |
| `GET /api/products`, `/products/{id}` | Browse and read phones |
| `GET /api/categories`, `/filters` | Shopping shortcuts and filter values |
| `GET /api/search`, `POST /api/search/query` | Plain-language and structured search |
| `POST /api/recommendations` | Ranked phones for structured requirements |
| `POST /api/chat` | Shoppie |
| `POST /api/compare` | Two or three phones |
| `GET /api/cart`, `POST /api/cart/items`, `PATCH` and `DELETE /api/cart/items/{id}` | Cart |
| `POST /api/checkout/preview` | Totals only. Nothing is ordered |

## Data

- **Catalogue:** the owner's workbook of fictional phones. Private and never committed.
- **Amazon ESCI:** Apache-2.0. Used only to measure search, never shown in the shop.

See the [Dataset card](docs/DATASET_CARD.md).

## Known limitations

- The real catalogue has not been imported or measured.
- There are no product photos. The pictures are original illustrations of six unbranded phones, labelled as such. Add an Image URL column to show photos.
- "More than 8GB" is treated as "8GB or more".
- Shoppie keeps earlier requirements until you change them or say "start over".
- English only. Requests are read by rules, so unusual wording may be treated as search words.
- The rate limit is per API process, and old sessions are not cleaned up automatically.

## Repository

| Folder | Contents |
|---|---|
| `backend/` | API, import and evaluation scripts, migrations, tests |
| `frontend/` | Website and its tests |
| `docs/` | Architecture, data, evaluation and deployment. [Design](docs/DESIGN.md) covers colours, type, pictures and motion |
| `legacy/streamlit_prototype/` | The original app, which used Ollama and Llama 3.2. See [Development history](docs/DEVELOPMENT_HISTORY.md) |
