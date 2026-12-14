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

## Free-tier-only deployment

> **Hugging Face Spaces walkthrough:** see [huggingface-spaces.md](huggingface-spaces.md) for the all-in-one Docker Space steps (root `Dockerfile` + Space README frontmatter are prepared in `deploy/huggingface/`).

Yes — with honest caveats. The all-in-one image (`Dockerfile.allinone`:
API on internal :8000 + Streamlit UI on public `$PORT`, sample docs seeded)
exists precisely for single-container free hosts. Verified locally:
API `/health` + UI both serve from the one entrypoint.

| Platform | What to deploy | Free-tier reality |
|---|---|---|
| **Google Cloud Run** ⭐ best free fit | `Dockerfile.allinone` as one service (min-instances 0), or `Dockerfile.api` + `Dockerfile.streamlit` as two | Generous free quotas (requests/CPU) after the $300 trial; card required. Scale-to-zero = cold starts (~seconds). Persistence: mount a GCS bucket at `/app/data` (`gcloud run deploy --add-volume name=data,type=cloud-storage,bucket=YOUR_BUCKET --add-volume-mount volume=data,mount-path=/app/data`) or accept seed-on-boot |
| **Hugging Face Spaces** (Docker SDK) | `Dockerfile.allinone` (Space listens on 7860 by default — our `$PORT` default matches) | Free CPU Spaces; filesystem ephemeral (index resets on restart — sample seed covers demos); persistent storage is paid |
| **Oracle Cloud Always-Free VM** | Full `docker-compose.yml` on an ARM Ampere free instance; images build natively arm64 | Genuinely free (not a trial) but scarce capacity + account/reclaim policies apply; best if you want the *whole* compose stack free |
| **Render** free web services | `Dockerfile.api` + `Dockerfile.streamlit` as two free web services | 512 MB RAM, spin-down after idle, ephemeral disk (seed-on-boot covers demos); 750 free hours/mo |
| **Streamlit Community Cloud** | UI only (`app_streamlit.py` + root requirements for streamlit/pandas/httpx) | Free, but API must be hosted elsewhere (e.g. Cloud Run above) and `API_BASE_URL` pointed at it; set the API key in the sidebar/secrets |
| Fly.io / Railway / DigitalOcean | — | No reliable free tier (paid/minimal credit trials) — skip if free-only is a hard constraint |

Deploy commands (Cloud Run example):

```bash
gcloud run deploy rag-system --source . --dockerfile Dockerfile.allinone \
  --region us-central1 --min-instances 0 --max-instances 1 \
  --set-env-vars ENVIRONMENT=production,API_KEY=<openssl rand -hex 32>,SEED_SAMPLE_DOCS=true,OPENROUTER_API_KEY=<optional>
# $PORT is injected by Cloud Run; our entrypoint honours it.
```

Free-tier caveats that apply everywhere above: ephemeral filesystems
(index resets — mitigated by seeding), cold starts after idle, and the
OpenRouter free models have their own rate limits (429 → extractive
fallback keeps the UI alive). None of these affect local/Compose deploys.
