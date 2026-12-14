# Audit — RagSystem (initial production build, 2026-12-14)

## Origin & detection

The repository contained **exactly one file**: an Apache-2.0 `LICENSE`
(commit `3cae011`, "Initial commit"). There was no code, no tests, no
configuration to audit. Per SKILL.md Phase 0 detection by repo name/purpose
and the user's instruction ("update into production grade repo as per its
nature"), the project was classified and built as:

**LLM app / RAG system (SKILL.md Module D)** — with a **Backend API (Module B)**
core. Evidence for the build choices below is the repo name (`Rag_system`)
plus the user's requirement for TDD/BDD, OWASP, benchmarks, GPL-3.0, and a
deployable platform.

**Assumptions (defaults, user unreachable):** offline-first (no paid APIs
required to run); TF-IDF retrieval instead of downloading a neural embedder
(deterministic, testable, air-gapped); extractive answers by default with an
optional OpenAI-compatible provider behind env config; single-process
in-memory index with JSON persistence (the honest scope for a v1); license
**GNU GPL-3.0-or-later** per explicit instruction. `SKILL.md` is not committed.

## What was built (all new — "before" is the empty commit)

- `app/` — FastAPI service: document ingest (JSON + .txt/.md upload with size
  caps), chunking, TF-IDF index + cosine search, cited query answers,
  optional LLM generation, API-key auth, rate limiting, JSON persistence
  with atomic writes, sample-doc seeding.
- `app_streamlit.py` — Streamlit UI (ask / ingest / upload) over the HTTP API.
- `tests/` — 42 tests: unit (chunking/embeddings/store/generation incl. mock
  LLM transport), API integration (auth, validation, upload, rate limits),
  BDD features (cited answers, honest no-context, 401s).
- `benchmarks/` — latency + golden-set retrieval eval (recall@3 = 1.0 on the
  4-question sample golden set; toy corpus — see BENCHMARKS.md caveats).
- Deployment: two Dockerfiles (API + Streamlit, non-root, `$PORT`-aware),
  Compose with persistent `./data` volume, CI (lint/test/security/docker),
  Dependabot.

## Findings addressed during the build (self-audit)

| # | Risk | Mitigation in code |
|---|---|---|
| 1 | Prompt injection via retrieved text / user question | Context delimited (`<<<CONTEXT>>>`), system prompt forbids following in-context instructions; output is text-only, never executed or used for authZ |
| 2 | Unauthenticated abuse of ingest/query | API-key auth (production fail-fast without ≥32-char key), rate limits (global 120/min, query 30/min, ingest 20/min), upload 1 MB cap, text 200k-char cap |
| 3 | Path traversal via source names / upload filenames | Source regex allowlist (no separators/`..`), stored content never written by filename |
| 4 | Malformed/binary uploads crashing ingest | Content-type allowlist (415), UTF-8 decode → 400, size → 413 |
| 5 | Index corruption on crash mid-save | Atomic tmp+rename persistence; load rebuilds TF-IDF deterministically |
| 6 | Silent wrong answers ("hallucinated" context) | No-context honesty path tested; every answer carries scored sources |
| 7 | Secret leakage | No keys in code/tests (env only); `.env` gitignored; see SECURITY.md |

## Known limits (honest)

- **TF-IDF ≠ neural embeddings.** Lexical overlap only: synonyms/paraphrases
  with no shared tokens will miss. Swap `TfidfIndex` behind the same
  interface for a neural embedder when quality demands it (documented).
- In-memory index + JSON persistence is single-process/single-node scope.
  Multi-replica deployment needs an external vector store (pgvector/Qdrant/etc.).
- Extractive answers quote chunks; they don't synthesize. The optional LLM
  provider needs your key and was verified with a mock transport only.
- Token/API-key auth is a shared secret, not per-user identity — no user
  accounts, roles, or revocation yet (next increment).
- Latency/recall numbers are on a 4-document toy corpus (see BENCHMARKS.md).

## Gates
lint **ok** (ruff E,F,I,UP,B,S) | format **ok** | tests **42 passed** |
coverage **95.3%** (gate 85%) | pip-audit **clean** | bandit **clean** |
Streamlit AppTest vs live API **ok** | Dockerfiles **buildx-check ok**
(image builds run in CI; sandbox container networking can't reach PyPI).
