"""TF-IDF embeddings + cosine search (pure numpy, fully offline).

This is a *retrieval* baseline, not a neural embedder: it has no model
downloads, no API keys, and deterministic scores — which makes the whole
pipeline runnable and testable anywhere. Swap `TfidfIndex` for a neural
embedding implementation behind the same fit/transform/search interface
when semantic quality matters (see docs/deployment.md notes).
"""

from __future__ import annotations

import math
import re
from collections import Counter

import numpy as np

_TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9'\-]*")


def tokenize(text: str) -> list[str]:
    return [t for t in _TOKEN_RE.findall(text.lower()) if len(t) >= 2]


class TfidfIndex:
    """Fits vocab/idf on a corpus and embeds texts into L2-normalised rows."""

    def __init__(self) -> None:
        self._vocab: dict[str, int] = {}
        self._idf: np.ndarray | None = None

    @property
    def vocab_size(self) -> int:
        return len(self._vocab)

    def fit(self, texts: list[str]) -> None:
        docs = [Counter(tokenize(t)) for t in texts]
        df: Counter[str] = Counter()
        for counts in docs:
            df.update(counts.keys())
        vocab = sorted(df)
        self._vocab = {t: i for i, t in enumerate(vocab)}
        n = max(len(texts), 1)
        self._idf = np.array(
            [math.log((1 + n) / (1 + df[t])) + 1.0 for t in vocab], dtype=np.float64
        )
        self._docs = docs

    def _vectorize_counts(self, counts: Counter[str]) -> np.ndarray:
        assert self._idf is not None
        vec = np.zeros(len(self._vocab), dtype=np.float64)
        for term, count in counts.items():
            idx = self._vocab.get(term)
            if idx is not None:
                vec[idx] = (1.0 + math.log(count)) * self._idf[idx]
        norm = np.linalg.norm(vec)
        return vec / norm if norm > 0 else vec

    @property
    def matrix(self) -> np.ndarray:
        rows = [self._vectorize_counts(c) for c in getattr(self, "_docs", [])]
        return np.vstack(rows) if rows else np.zeros((0, len(self._vocab)))

    def embed_query(self, query: str) -> np.ndarray:
        if self._idf is None:
            raise RuntimeError("index not fitted")
        return self._vectorize_counts(Counter(tokenize(query)))
