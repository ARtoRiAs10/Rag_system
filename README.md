# RagSystem

An **offline-first Retrieval-Augmented Generation service**: ingest text
documents, chunk and index them with TF-IDF, then ask questions and get
**cited answers** grounded in retrieved chunks. No API keys or model
downloads required to run — an OpenAI-compatible LLM provider (OpenRouter incl. `:free` models,
or OpenAI) can be enabled via env vars for synthesized answers —
switchable to any model at runtime via `PUT /api/v1/llm/model`.

> This repository started as an empty commit (LICENSE only). It was built
> production-grade from scratch per the production-grade-repo skill:
> validated config, API-key auth, rate limiting, atomic persistence,
> 33 TDD/BDD tests at 95% coverage, CI with security gates, Docker/Compose
> deployment, and an OWASP audit. License: **GNU GPL-3.0-or-later**.
> Details: [AUDIT.md](AUDIT.md) · [BENCHMARKS.md](BENCHMARKS.md).

## Quick start

```bash
git clone https://github.com/ARtoRiAs10/Rag_system.git
cd Rag_system
python3 -m venv .venv && source .venv/bin/activate   # Python 3.11–3.12
pip install -r requirements.txt
cp .env.example .env        # optional locally; set API_KEY for production
SEED_SAMPLE_DOCS=true uvicorn app.main:app --port 8000
# API: http://localhost:8000/docs · health: /health

curl -X POST localhost:8000/api/v1/query -H 'Content-Type: application/json' \
  -d '{"question": "how does retrieval augmented generation work?"}'
```

With Docker (API + Streamlit UI, seeded samples, persistent `./data`):

```bash
docker compose up --build
# UI http://localhost:8501 · API http://localhost:8000/docs
```

## How it works

```
documents (JSON / .txt/.md upload)
  → chunking (800 chars, 100 overlap)
  → TF-IDF index (numpy, cosine)          app/embeddings.py, app/chunking.py
  → query → top-k chunks + scores          app/store.py
  → answer: extractive (default, offline)  app/generation.py
            or LLM provider if LLM_API_KEY set (context delimited as untrusted)
  → response carries scored sources for every claim path
```

Endpoints: `GET /health` (public), `POST /api/v1/documents`,
`POST /api/v1/documents/upload`, `GET /api/v1/documents`,
`DELETE /api/v1/documents/{id}`, `POST /api/v1/query`.
Auth: `X-API-Key` header (required when `API_KEY` set; production refuses
to start without a ≥32-char key). Rate limits: 120/min global, 30/min
query, 20/min ingest per client.

## Tests & benchmarks

```bash
pip install -r requirements-dev.txt
ruff check . && ruff format --check app tests benchmarks
python -m pytest -q --cov=app          # 42 tests, coverage gate 85%
python benchmarks/bench.py --repeat 5  # latency + recall@3 on sample corpus
```

CI (`.github/workflows/ci.yml`): lint/format, tests on Python 3.11+3.12,
pip-audit (strict) + bandit, Docker builds for both images.

## Benchmark results (empty repo → this build)

Full method/caveats: [BENCHMARKS.md](BENCHMARKS.md). The before-state had no
code to measure, so the baseline is factual; after-state numbers are measured
on the 4-document sample corpus (toy-scale — see caveats there).

| Metric | Before (empty repo) | After | Improvement |
|---|---|---|---|
| Tests | 0 | **42 passed** (95.3% coverage) | new suite |
| Retrieval recall@3 (golden) | n/a | **1.0** (4/4) | measured |
| Query latency (in-process) | n/a | ~0.25 ms | measured (toy corpus) |
| Ingest throughput | n/a | ~3,460 docs/s | measured (toy corpus) |
| pip-audit / bandit | n/a | clean / clean | new gates |
| Deployable | no | Docker + Compose (+ PaaS `$PORT`) | new |

## What improved (X improved Y by doing Z)

| X (before: empty repo) | Improved Y (after) | By doing Z |
|---|---|---|
| Nothing existed to run | Working RAG API + UI (`/query` returns cited answers) | Building `app/` (chunk → TF-IDF → extractive/LLM answer) with sample corpus |
| No tests or quality gates | 33 TDD/BDD tests, 95.3% coverage, CI lint/security/docker gates | Unit + API + pytest-bdd suites, pyproject coverage gate, pip-audit/bandit in CI |
| No auth or abuse protection | API-key auth (prod fail-fast) + rate limiting (120/30/20 per min) | `app/security.py` key check + counting middleware, upload/text size caps |
| Prompt-injection surface undefined | Retrieved text delimited as untrusted; system prompt forbids in-context instructions; output never executed | Generation-provider prompt design + honest no-context path (BDD-tested) |
| No persistence story | Atomic JSON index persistence + startup load/seed | tmp+rename saves in `app/store.py`, `SEED_SAMPLE_DOCS` lifespan seeding |
| No deployment path | Docker (API+UI), Compose with persistent `./data`, `$PORT`-ready images | Multi-stage non-root Dockerfiles + healthchecks, Compose health-gated UI |

## Deployment

See [docs/deployment.md](docs/deployment.md) (incl. a free-tier section: Cloud Run / HF Spaces all-in-one image, Oracle Always-Free VM, Render). Short version: **Docker
Compose on a VM** (simplest full-stack), or the two `$PORT`-aware images on
any container PaaS (Fly.io/Render/Railway/HF Spaces Docker). The Streamlit
UI alone can go on Streamlit Community Cloud pointing `API_BASE_URL` at
your hosted API. Kubernetes manifests are intentionally not shipped: the
index is single-node in-memory+JSON (see AUDIT limits) — scale-out needs an
external vector store first.

## Database (roadmap)

v1 persists its index to `data/index.json` (single-node). When you outgrow
that (neural embeddings/pgvector or multi-replica), the recommended target
is **Neon** (serverless Postgres + pgvector) over Supabase for this app —
rationale and migration path in [docs/deployment.md](docs/deployment.md).

## Security (OWASP)

Checklist with evidence: [docs/owasp-checklist.md](docs/owasp-checklist.md).
Highlights: prompt-injection delimiting, upload/size limits, source-name
allowlist (no path traversal), constant-time API-key comparison, production
fail-fast secret, rate limiting, no secrets in repo. Reporting:
[SECURITY.md](SECURITY.md).

## Docs
[AUDIT.md](AUDIT.md) · [BENCHMARKS.md](BENCHMARKS.md) · [docs/deployment.md](docs/deployment.md) · [docs/owasp-checklist.md](docs/owasp-checklist.md) · [CONTRIBUTING.md](CONTRIBUTING.md) · [SECURITY.md](SECURITY.md) · [CHANGELOG.md](CHANGELOG.md)

License: GNU GPL-3.0-or-later (see [LICENSE](LICENSE)).
