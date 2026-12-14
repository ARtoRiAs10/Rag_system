# Changelog

## [1.0.0] — initial production build (branch `production-grade-upgrade`)
The repository previously contained only an Apache-2.0 LICENSE (commit `3cae011`).
This release builds the system from scratch:

### Added (post-audit follow-up)
- OpenRouter-based LLM generation: `OPENROUTER_API_KEY` env (free-tier
  friendly, default model `openrouter/free`), any model id via `LLM_MODEL`,
  runtime switching via `PUT /api/v1/llm/model` + `GET /api/v1/llm/config`.
  Provider resolution: explicit `LLM_PROVIDER` > OpenRouter key > OpenAI key
  > extractive. Verified live against OpenRouter (200) during development;
  tests hermetic via mock transport.

### Added
- FastAPI RAG service: document ingest (JSON + .txt/.md upload), chunking,
  TF-IDF/cosine retrieval, cited extractive answers (offline default) with an
  optional OpenAI-compatible LLM provider, JSON index persistence (atomic
  writes), sample-corpus seeding.
- Streamlit UI (ask / ingest / upload) over the HTTP API.
- Security: API-key auth with production fail-fast secret, rate limiting
  (global/query/ingest buckets), upload/text size caps, source-name allowlist.
- Tests: 33 (unit + API + BDD), coverage gate 85% (measured 95.3%).
- Benchmark harness (latency + golden recall@3), CI (lint/test/security/docker),
  Dependabot, pre-commit-ready ruff config.
- Deployment: non-root `$PORT`-aware Dockerfiles (API + Streamlit), Compose
  with persistent `./data` volume and health-gated UI.
- License: **GNU GPL-3.0-or-later** (per maintainer instruction, replaces Apache-2.0).
