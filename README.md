# Specora

A shop that understands requests written in plain language, checks every must-have against the catalogue, and shows where each statement comes from.

It holds **24,187 real products in 27 categories**: furniture, lighting, kitchen, home, audio, computer accessories, tools, luggage and more. No clothing.

> Language understanding reads the request and explains the evidence. The application owns product facts, eligibility, ranking limits and the cart.

![Specora home page](docs/images/home.png)

![The camera move, at the grain of the leather](docs/images/close-up.png)

![Search results for "dining chair in natural wood under 25 inches wide"](docs/images/search.png)

*Product data, images and 3D models: Amazon.com, from [Amazon Berkeley Objects](https://registry.opendata.aws/amazon-berkeley-objects/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Full credit and changes are in [NOTICE.md](NOTICE.md).*

## Status

| | |
|---|---|
| Working and tested | Import of the real catalogue, filters by category, hybrid search, cited answers, Shoppie, comparison, cart, checkout preview, phone and desktop layouts |
| Limited by the data | **No prices, stock or ratings exist in this dataset.** Budgets, price sorting and cheaper alternatives work only for products with a price, so here the shop explains that it can't apply them. There are no monitors, and few electronics |
| Not evaluated | The optional language model. It is tested with simulated responses only |
| Not done | Public hosting. Orders and payments are not part of this project |

## Features

- **Search by sentence.** "Desk under 120 cm wide" or "only show products with Bluetooth" becomes filters you can see, change and remove.
- **Filters that fit the category.** Brightness for bulbs, thread count for sheets, width for sofas. Nobody is asked for a sofa's RAM.
- **Strict must-haves.** A product with an unlisted value never passes, and the page shows how many each requirement removed. If nothing can be checked, it says so and offers the results without that requirement.
- **Shoppie.** A guide that remembers earlier requirements, compares what is on show, suggests similar products, and drops old filters when you move to another category.
- **Sources.** Every product statement cites a catalogue record, with its licence. Missing values are shown as "Not listed", never as "No".
- **Real pictures**, matched to each product by the dataset itself.
- **An opening picture you can explore.** Drag, swipe or use the buttons to move from a whole leather armchair to its grain. It is rendered from the product's own 3D model.
- **Comparison** of up to three products, a **cart** that survives a reload, and a **checkout preview** that places no order.
- **Plain failures.** If the API is down, slow, empty or sends something unreadable, each page says so and offers to try again.

| Shoppie | Comparison |
|---|---|
| ![Shoppie narrowing the results](docs/images/shoppie.png) | ![Three chairs compared](docs/images/compare.png) |

| Product | Checkout preview |
|---|---|
| ![Product page](docs/images/product.png) | ![Checkout preview](docs/images/checkout.png) |

| Home on a phone | Product | Comparison |
|---|---|---|
| ![Home](docs/images/phone-home.png) | ![Product](docs/images/phone-product.png) | ![Comparison](docs/images/phone-compare.png) |

## How it works

```mermaid
flowchart LR
    A[Plain-language request] --> B[Kind, must-haves and preferences]
    B --> C[SQL eligibility]
    C --> D[Hybrid search]
    D --> E[Ranking]
    E --> F[Cited explanation]
    F --> G[Shop]
```

- **Retrieval.** BM25 and BGE-small embeddings in pgvector, joined by reciprocal rank fusion, then reranked. Runs only among eligible products. [Design](docs/RETRIEVAL_DESIGN.md)
- **Evidence-grounded answers.** Sentences are built from catalogue facts and checked against their citations. A language model is optional, and its answer is discarded if any sentence fails the check. [Design](docs/RAG_DESIGN.md)
- **Ranking.** By relevance to the words used. Phones also keep the original prototype's preference formula, and out-of-stock items come last.

More in [Architecture](docs/ARCHITECTURE.md).

**Stack:** Next.js, React, TypeScript and Tailwind CSS. FastAPI, Pydantic, SQLAlchemy and Alembic. PostgreSQL with pgvector. ONNX Runtime. No Ollama and no required API key.

## Run locally

With Docker:

```bash
echo "POSTGRES_PASSWORD=$(openssl rand -hex 24)" > .env
docker compose up -d --build --wait
docker compose run --rm api python -m scripts.import_abo /tmp/abo --download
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
uv run python -m scripts.import_abo --sample   # 909 products in this repository, quick to try
uv run python -m scripts.import_abo ../data/abo --download   # or all 24,187. Downloads 94 MB, and the first run is slow
uv run uvicorn app.main:app --port 8000
```

Site, in another:

```bash
cd frontend
npm ci
npm run dev                                    # http://localhost:3000
```

The first import also downloads the 130 MB embedding model. Imports can be repeated: unchanged products are skipped.

Settings have working local defaults. They are listed in `backend/.env.example`, `frontend/.env.example` and [Deployment](docs/DEPLOYMENT.md#settings).

## Tests

```bash
cd backend && uv run pytest && uv run ruff check .
cd frontend && npm run lint && npm run typecheck && npm test && npm run build
cd frontend && npx playwright install chromium && npm run e2e
```

The end-to-end tests need the API running with `RATE_LIMIT_PER_MINUTE=5000`, on a database holding the sample catalogue and the made-up phones:

```bash
uv run python -m scripts.import_abo --sample
uv run python -m scripts.create_demo_catalogue
uv run python -m scripts.import_catalogue ../data/demo-catalogue.xlsx --source demonstration
```

| Suite | Last result (2027-01-01) |
|---|---|
| Backend | 221 passed |
| Frontend unit | 48 passed |
| End to end, desktop and phone | 87 passed, 5 skipped (each needs a keyboard, a mouse or a touch screen that the device lacks) |

## Measured results

On all 24,187 products:

| Check | Result |
|---|---|
| Products that broke a requirement, in 1,080 random searches | 0 of 143,326 |
| Sort orders right | 216 of 216 |
| Statements citing the right product | 648 of 648 |
| Search relevance, NDCG@10 over 423 seller keywords | hybrid 0.276, the shop 0.256, keywords 0.250, embeddings 0.253. The differences are within the margin of error |

Relevance is scored against the sellers' own hidden keywords, which miss many products that fit, so read it as a comparison between systems. The [evaluation report](docs/EVALUATION_REPORT.md) has every category, the methods, the limits and the older Amazon ESCI phone benchmark.

## API

Interactive documentation is at `/api/docs` on the API.

| Method and path | Purpose |
|---|---|
| `GET /api/health`, `/catalogue` | Status, and what is imported |
| `GET /api/products`, `/products/{id}` | Browse and read products |
| `GET /api/categories`, `/filters` | Categories, and the filters that fit the current search |
| `GET /api/search`, `POST /api/search/query` | Plain-language and structured search |
| `POST /api/recommendations` | Ranked products for structured requirements |
| `POST /api/chat` | Shoppie |
| `POST /api/compare` | Two or three products |
| `GET /api/cart`, `POST /api/cart/items`, `PATCH` and `DELETE /api/cart/items/{id}` | Cart |
| `POST /api/checkout/preview` | Totals only. Nothing is ordered |

## Data

- **Amazon Berkeley Objects:** CC BY 4.0. The shop's products. 147,702 records were audited and 24,187 kept. See the [Catalogue audit](docs/CATALOGUE_AUDIT.md).
- **Amazon ESCI:** Apache-2.0. Used only to measure search, never shown in the shop.
- **60 made-up phones:** used by tests only. Importing the real catalogue removes them.

See the [Dataset card](docs/DATASET_CARD.md).

## Known limitations

- The catalogue is a historical research dataset. Nothing in it is a current offer, and it has no prices.
- Specifications are read from listing text. Some listings are wrong, and a few products are on the wrong shelf.
- "More than 8 hours" is treated as "8 hours or more".
- English only. Requests are read by rules, so unusual wording may be treated as search words.
- Checked in Chromium only, and not by a person using a screen reader.
- The rate limit is per API process, and old sessions are not cleaned up automatically.

## Repository

| Folder | Contents |
|---|---|
| `backend/` | API, import and evaluation scripts, migrations, tests |
| `frontend/` | Website and its tests |
| `docs/` | Architecture, data, evaluation and deployment. [Design](docs/DESIGN.md) covers colours, type, pictures and motion |
| `legacy/streamlit_prototype/` | The original app, which used Ollama and Llama 3.2. See [Development history](docs/DEVELOPMENT_HISTORY.md) |
