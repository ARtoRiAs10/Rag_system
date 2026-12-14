"""Thread-safe in-memory chunk store with optional JSON persistence.

Persistence stores source texts + metadata only; the TF-IDF matrix is
rebuilt on load (deterministic). Writes are atomic (tmp + os.replace).
"""

from __future__ import annotations

import json
import os
import threading
import uuid
from dataclasses import dataclass

import numpy as np

from .chunking import split_text
from .config import settings
from .embeddings import TfidfIndex


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    doc_id: str
    source: str
    text: str


@dataclass(frozen=True)
class Hit:
    chunk: Chunk
    score: float


class DocumentStore:
    def __init__(self, chunk_size: int | None = None, overlap: int | None = None):
        self._chunks: list[Chunk] = []
        self._index = TfidfIndex()
        self._lock = threading.RLock()
        self._chunk_size = chunk_size or settings.CHUNK_SIZE
        self._overlap = overlap if overlap is not None else settings.CHUNK_OVERLAP

    # ── mutation ─────────────────────────────────────────────────────────────
    def add_document(self, source: str, text: str) -> dict:
        pieces = split_text(text, self._chunk_size, self._overlap)
        doc_id = uuid.uuid4().hex
        with self._lock:
            for piece in pieces:
                self._chunks.append(
                    Chunk(chunk_id=uuid.uuid4().hex, doc_id=doc_id, source=source, text=piece)
                )
            self._refit()
        return {"doc_id": doc_id, "source": source, "n_chunks": len(pieces)}

    def delete_document(self, doc_id: str) -> bool:
        with self._lock:
            before = len(self._chunks)
            self._chunks = [c for c in self._chunks if c.doc_id != doc_id]
            if len(self._chunks) == before:
                return False
            self._refit()
            return True

    def _refit(self) -> None:
        self._index.fit([c.text for c in self._chunks])

    # ── reads ────────────────────────────────────────────────────────────────
    def list_documents(self) -> list[dict]:
        with self._lock:
            docs: dict[str, dict] = {}
            for c in self._chunks:
                entry = docs.setdefault(
                    c.doc_id, {"doc_id": c.doc_id, "source": c.source, "n_chunks": 0}
                )
                entry["n_chunks"] += 1
            return sorted(docs.values(), key=lambda d: d["source"])

    def stats(self) -> dict:
        with self._lock:
            return {"documents": len({c.doc_id for c in self._chunks}), "chunks": len(self._chunks)}

    def search(self, query: str, top_k: int = 3) -> list[Hit]:
        with self._lock:
            if not self._chunks:
                return []
            q = self._index.embed_query(query)
            scores = self._index.matrix @ q
            order = np.argsort(-scores)[:top_k]
            return [
                Hit(chunk=self._chunks[int(i)], score=float(scores[int(i)]))
                for i in order
                if float(scores[int(i)]) > 0.0
            ]

    # ── persistence ──────────────────────────────────────────────────────────
    def save(self, path: str) -> str:
        with self._lock:
            payload = {
                "documents": [
                    {"doc_id": c.doc_id, "source": c.source, "text": c.text} for c in self._chunks
                ]
            }
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(payload, f)
        os.replace(tmp, path)
        return path

    def load(self, path: str) -> int:
        if not os.path.exists(path):
            return 0
        with open(path, encoding="utf-8") as f:
            payload = json.load(f)
        with self._lock:
            self._chunks = [
                Chunk(
                    chunk_id=uuid.uuid4().hex,
                    doc_id=item["doc_id"],
                    source=item["source"],
                    text=item["text"],
                )
                for item in payload.get("documents", [])
            ]
            self._refit()
            return len(self._chunks)
