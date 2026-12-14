"""Benchmarks: ingest/query latency + retrieval quality (recall@3) on the
sample corpus in data/sample_docs/. Goldens: question -> expected source.

    python benchmarks/bench.py --repeat 5 --json benchmarks/after.json

Retrieval uses DocumentStore.search directly (in-process). Latency numbers
exclude HTTP overhead; they characterize chunk+index+search cost.
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import statistics
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

GOLDEN = [
    ("how does retrieval augmented generation work?", "rag-basics.md"),
    ("what is the CAP theorem in distributed systems?", "distributed-systems.md"),
    ("how do I build APIs with FastAPI and Pydantic?", "python-fastapi.md"),
    ("why do ocean currents affect coastal climate?", "climate.md"),
]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repeat", type=int, default=5)
    ap.add_argument("--json", default=None)
    args = ap.parse_args()

    from app.store import DocumentStore

    docs = sorted(glob.glob("data/sample_docs/*.md"))
    texts = {os.path.basename(p): open(p, encoding="utf-8").read() for p in docs}

    store = DocumentStore()
    t0 = time.perf_counter()
    for name, text in texts.items():
        store.add_document(name, text)
    ingest_s = time.perf_counter() - t0

    # retrieval quality
    hits_at_3 = 0
    for question, expected in GOLDEN:
        top = store.search(question, top_k=3)
        if any(h.chunk.source == expected for h in top):
            hits_at_3 += 1
    recall = hits_at_3 / len(GOLDEN)

    def timed(fn):
        samples = []
        for _ in range(args.repeat):
            t0 = time.perf_counter()
            fn()
            samples.append(time.perf_counter() - t0)
        return round(statistics.mean(samples), 5)

    out = {
        "n_docs": len(texts),
        "stats": store.stats(),
        "ingest_all_s": round(ingest_s, 5),
        "ingest_docs_per_s": round(len(texts) / ingest_s, 1) if ingest_s else None,
        "query_mean_s": timed(lambda: store.search("how does retrieval work?", top_k=3)),
        "recall_at_3": recall,
        "golden": [{"question": q, "expected": e} for q, e in GOLDEN],
        "repeat": args.repeat,
    }
    print(json.dumps(out, indent=2))
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(out, f, indent=2)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
