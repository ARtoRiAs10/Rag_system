# Deployment — RagSystem

**Best fit: Docker on a VM or any container PaaS.** The service is a single
stateless-ish API container + a Streamlit UI container, with state in one
directory (`DATA_DIR`, default `./data` → `index.json` + sample docs).

## Docker Compose (recommended)

```bash
cp .env.example .env   # set a real API_KEY first: openssl rand -hex 32
docker compose up --build -d
# UI http://127.0.0.1:8501 · API http://127.0.0.1:8000/health
docker compose logs -f api
```

Compose seeds the sample corpus (`SEED_SAMPLE_DOCS=true`) and persists the
index in `./data/index.json` on the host volume. Ports bind to localhost —
put Caddy/nginx/an SSH tunnel in front for public TLS access.

## Container PaaS (Fly.io / Render / Railway / HF Spaces Docker)

Both images honour `$PORT`:
- API: `Dockerfile.api` (uvicorn on `${PORT:-8000}`), health at `/health`
- UI: `Dockerfile.streamlit` (Streamlit on `${PORT:-8501}`), set
  `API_BASE_URL` to your API's public URL and (if set) the key in the UI sidebar

Persistent disk: mount a volume at `/app/data` (or set `DATA_DIR` to your
mounted path) or the index resets on redeploy. Set `ENVIRONMENT=production`
and a real `API_KEY` (≥32 chars) — the app refuses to start without one.

**Streamlit Community Cloud** can host *only the UI* (`app_streamlit.py`),
pointed at an API hosted elsewhere — it cannot run the API/index.
**Vercel** is not suitable (no long-running FastAPI services/state).

## Configuration (env)
`API_KEY`, `ENVIRONMENT`, `DATA_DIR`, `SEED_SAMPLE_DOCS`,
`PERSIST_INDEX`, `RATE_LIMIT_ENABLED`, `CHUNK_SIZE/OVERLAP`,
`LLM_API_KEY`/`LLM_MODEL`/`LLM_BASE_URL` (optional; unset = offline
extractive answers — documents are then never sent anywhere).

## Scaling notes (honest)
Single-process in-memory TF-IDF + JSON persistence is v1 scope. For
multi-replica or large corpora: swap `TfidfIndex` for a neural embedder +
external vector store (pgvector/Qdrant) behind `app/store.py`'s interface,
and put the index file on shared storage. Kubernetes manifests are
intentionally not shipped until that storage layer exists.

## Database choice: Neon vs Supabase (when you outgrow JSON persistence)

Current v1 stores the index in `data/index.json` (single-node scope, see
AUDIT.md). You only *need* a database when you (a) switch TF-IDF → neural
embeddings + pgvector, (b) run >1 replica, or (c) need durable audit/query
history. When that day comes:

| | **Neon** (recommended for this app) | **Supabase** |
|---|---|---|
| What it is | Serverless PostgreSQL, nothing bundled | Postgres + Auth, Storage, Edge Functions, Realtime |
| pgvector | ✅ first-class (`vector` extension, good ANN perf) | ✅ pgvector supported |
| Auth fit | We already have API-key auth in-app; Neon stays storage-only | Built-in user Auth would replace/augment API keys — nice if you want real user accounts, but couples app logic to their auth model + RLS policies |
| Ops | Branching, autosuspend-to-zero (cost ~$0 idle), instant scale | Generous free tier, but projects pause after inactivity on free |
| Lock-in | Plain Postgres + `DATABASE_URL` | Plain Postgres core, but app code tends to grow Supabase-client coupling |

**Recommendation: Neon.** This service owns its auth already, needs plain
Postgres + pgvector, and benefits from Neon branching (preview DB per
deploy) and scale-to-zero cost. Pick **Supabase** only if the roadmap
wants its bundled user-auth/storage/dashboard instead of building them.
Other credible options: **Qdrant Cloud** (best pure vector search, less
relational), **Turso** (SQLite/libSQL edge, no pgvector), **Pinecone**
(managed vectors, pricier). Migration path: implement `DocumentStore`
persistence against `DATABASE_URL` (SQLAlchemy) storing chunks+embeddings,
keep TF-IDF/JSON as the no-DB fallback — interface already isolates this in
`app/store.py`.
