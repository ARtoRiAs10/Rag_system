# Benchmarks — RagSystem

Reproduce: `python benchmarks/bench.py --repeat 5 --json benchmarks/after.json`

## Before → after

The "before" state is commit `3cae011`: the repository contained only a
LICENSE file. There was no code to benchmark, so the baseline is factual,
not measured:

| Metric | Before (empty repo) | After (1.0.0) | Δ |
|---|---|---|---|
| Source files | 0 | 10 (`app/` + UI) | new |
| Tests | 0 | **33 passed** (unit/API/BDD) | new |
| Coverage | n/a | **95.3%** (CI gate 85%) | new |
| Endpoints | 0 | 6 (health, ingest×2, list, delete, query) | new |
| Retrieval recall@3 (golden set) | n/a (nothing to retrieve) | **1.0** (4/4 questions) | measured |
| Ingest throughput (sample corpus) | n/a | ~3,460 docs/s (in-process) | measured |
| Query latency (in-process, toy corpus) | n/a | ~0.25 ms mean | measured |
| pip-audit / bandit | n/a | clean / clean | new gates |

Raw data: `benchmarks/before.json` (empty-repo facts), `benchmarks/after.json`
(measured). **Caveats:** the corpus is 4 short documents (4 chunks) — latency
and recall numbers characterize the harness and correctness on toy data, not
production scale. Re-run `bench.py` against your own corpus before quoting
them. The golden questions are lexical-overlap-friendly by construction;
TF-IDF recall on paraphrased questions will be lower (see AUDIT limits).

## What the numbers do and don't prove
- Proves: ingest→chunk→index→search→cite path works end-to-end, retrieval
  ranks the right toy document first for each golden question, and the
  no-context path triggers correctly (BDD-tested).
- Doesn't prove: semantic retrieval quality, LLM answer quality, or
  performance at 10k+ documents. Those need a neural embedder, a real
  golden set, and load testing — tracked in AUDIT.md.
