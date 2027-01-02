# Deployment

**Status: not deployed.** Both images were built and the stack was run in containers before the multi-category catalogue was added. The new import has been run outside containers only. No hosting account was available.

## Parts

| Part | Needs |
|---|---|
| Database | PostgreSQL 16 with pgvector |
| API (`backend/Dockerfile`) | `DATABASE_URL`. The embedding model is inside the image. No GPU |
| Site (`frontend/Dockerfile`) | `BACKEND_URL`. Node 20.9 or later if run without Docker |

## One machine with Docker

```bash
echo "POSTGRES_PASSWORD=$(openssl rand -hex 24)" > .env
docker compose up -d --build --wait
docker compose run --rm api python -m scripts.import_abo /tmp/abo --download
```

The last command downloads about 94 MB from Amazon's open data bucket, checks it, and writes 24,187 products. The import took 80 seconds here when most embeddings already existed. **A first import also computes about 24,000 embeddings on the CPU and takes much longer.** It can be stopped and run again.

Then open http://localhost:3000. Only the site is published. The API and database stay on the internal network.

Put an HTTPS proxy in front and set `SESSION_COOKIE_SECURE=true` and `CORS_ORIGINS=https://your-domain`.

## Separate hosts

1. Create a PostgreSQL database that offers pgvector. The first migration runs `CREATE EXTENSION vector`, which needs permission to create extensions.
2. Deploy `backend/` from its Dockerfile. Run `alembic upgrade head` as the release command, before new code receives traffic. Health check: `/api/health`.
3. Import the catalogue from your computer, using the production `DATABASE_URL`. This also removes the made-up phones if they are there. Product pictures load from Amazon's open data bucket through the site's image optimiser, so the site needs outbound access to it.
4. Deploy `frontend/` from its Dockerfile, or to a Next.js host with `frontend` as the root folder. Set `BACKEND_URL`.
5. Check `https://your-domain/api/health`. It should show the expected number of products and `"dense_retrieval": true`.

Without Docker: `uv sync --no-default-groups` then `uvicorn app.main:app` for the API, and `npm ci && npm run build && npm start` for the site.

## Settings

API:

| Variable | Default | Purpose |
|---|---|---|
| `APP_ENV` | `development` (`production` in the image) | Production requires `DATABASE_URL` and rejects `*` in CORS |
| `DATABASE_URL` | local database | `postgres://` and `postgresql://` both work |
| `CORS_ORIGINS` | `http://localhost:3000` | Comma-separated. Only matters if browsers call the API directly |
| `SESSION_COOKIE_SECURE` | `false` | Set to `true` on HTTPS |
| `LOG_LEVEL` | `INFO` | |
| `RATE_LIMIT_PER_MINUTE` | `60` | Per visitor, per API process |
| `RECORD_SEARCH_EVENTS` | `true` | Stores search text without saying who searched |
| `EMBEDDING_PROVIDER`, `EMBEDDING_MODEL`, `EMBEDDING_REVISION`, `MODEL_CACHE_DIR` | BGE small, pinned | `none` turns off search by meaning |
| `RERANKER` | `features` | `cross_encoder` was slower and not better. The image does not include its model |
| `GENERATION_PROVIDER`, `GENERATION_BASE_URL`, `GENERATION_MODEL`, `GENERATION_API_KEY`, `GENERATION_TIMEOUT_SECONDS` | `none` | Optional model |
| `FORWARDED_ALLOW_IPS` | `127.0.0.1` | Proxies whose `X-Forwarded-For` is trusted |

Site: `BACKEND_URL`, read at run time and never sent to browsers.

`FORWARDED_ALLOW_IPS=*` is safe only if the API is unreachable except through the site, as in the compose file. Your outer proxy must **replace** any `X-Forwarded-For` a visitor sends, or the rate limit can be dodged.

## Updating data

```bash
cd backend
uv run python -m scripts.import_abo ../data/abo --report-only   # count, write nothing
uv run python -m scripts.import_abo ../data/abo                 # upsert products, documents and embeddings
uv run python -m scripts.build_embeddings         # only if embeddings failed or the model changed
```

Imports can be repeated. Unchanged rows and embeddings are skipped. The API notices a new import on the next search.

## Operations

- `/api/health` returns 503 if the database is down. The shop recovered by itself when the database returned (tested).
- Back up the database. Carts and sessions exist only there.
- Nothing removes old sessions or search text yet. Schedule a cleanup that matches your privacy policy.
- The rate limit counts per process. Use a limit at the proxy if you run several.
