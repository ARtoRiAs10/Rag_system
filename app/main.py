"""RagSystem API: ingest documents, search, answer with citations."""

from __future__ import annotations

import logging
import os
import re
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .config import settings
from .generation import get_provider, set_llm_model
from .security import RateLimitMiddleware, require_api_key
from .store import DocumentStore

logging.basicConfig(
    level=settings.LOG_LEVEL.upper(),
    format='{"time":"%(asctime)s","level":"%(levelname)s","logger":"%(name)s","msg":"%(message)s"}',
)
logger = logging.getLogger("rag.api")

store = DocumentStore()
INDEX_PATH = os.path.join(settings.DATA_DIR, "index.json")
_SOURCE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 _.\-]{0,127}$")


def _persist() -> None:
    if settings.PERSIST_INDEX:
        try:
            store.save(INDEX_PATH)
        except OSError as exc:
            logger.warning("index persistence failed: %s", exc)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    loaded = store.load(INDEX_PATH)
    if loaded:
        logger.info("loaded %d chunks from %s", loaded, INDEX_PATH)
    elif settings.SEED_SAMPLE_DOCS:
        import glob as _glob

        for path in sorted(_glob.glob(os.path.join(settings.DATA_DIR, "sample_docs", "*.md"))):
            with open(path, encoding="utf-8") as f:
                store.add_document(os.path.basename(path), f.read())
        logger.info("seeded sample docs from %s", settings.DATA_DIR)
    if not settings.API_KEY:
        logger.warning("API_KEY unset: authentication DISABLED (dev mode only)")
    yield


app = FastAPI(
    title="RagSystem",
    description="Offline-first RAG: ingest text, TF-IDF retrieval, cited answers.",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs" if settings.ENVIRONMENT != "production" else None,
    redoc_url=None,
)
app.add_middleware(RateLimitMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins(),
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type", "X-API-Key"],
)


class DocumentIn(BaseModel):
    source: str = Field(min_length=1, max_length=128)
    text: str = Field(min_length=1)


class QueryIn(BaseModel):
    question: str = Field(min_length=1, max_length=1000)
    top_k: int = Field(default=3, ge=1, le=10)


def _validate_source(source: str) -> str:
    source = source.strip()
    if not _SOURCE_RE.match(source) or ".." in source:
        raise HTTPException(status_code=422, detail="Invalid source name")
    return source


def _validate_text(text: str) -> str:
    if len(text) > settings.MAX_TEXT_CHARS:
        raise HTTPException(status_code=413, detail="Document too large")
    if not text.strip():
        raise HTTPException(status_code=422, detail="Document text is empty")
    return text


@app.get("/health", include_in_schema=False)
def health():
    return {"status": "healthy", **store.stats()}


@app.get("/", include_in_schema=False)
def root():
    return {"service": "rag-system", "version": "1.0.0", "env": settings.ENVIRONMENT}


@app.post(
    "/api/v1/documents",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_api_key)],
)
def add_document(payload: DocumentIn):
    result = store.add_document(_validate_source(payload.source), _validate_text(payload.text))
    _persist()
    return result


@app.post(
    "/api/v1/documents/upload",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_api_key)],
)
async def upload_document(file: UploadFile = File(...)):
    if file.content_type not in ("text/plain", "text/markdown", "application/octet-stream"):
        raise HTTPException(status_code=415, detail="Only .txt/.md uploads are supported")
    raw = await file.read(settings.MAX_UPLOAD_BYTES + 1)
    if len(raw) > settings.MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Upload too large")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="File is not valid UTF-8 text") from None
    source = _validate_source(os.path.basename(file.filename or "upload"))
    result = store.add_document(source, _validate_text(text))
    _persist()
    return result


@app.get("/api/v1/documents", dependencies=[Depends(require_api_key)])
def list_documents():
    # NOTE: stats() also has a "documents" count -- list must win.
    return {**store.stats(), "documents": store.list_documents()}


@app.delete(
    "/api/v1/documents/{doc_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_api_key)],
)
def delete_document(doc_id: str):
    if not re.fullmatch(r"[A-Za-z0-9]+", doc_id):
        raise HTTPException(status_code=404, detail="Document not found")
    if not store.delete_document(doc_id):
        raise HTTPException(status_code=404, detail="Document not found")
    _persist()
    return None


@app.get("/api/v1/llm/config", dependencies=[Depends(require_api_key)])
def llm_config():
    provider = get_provider()
    return {
        "provider": provider.name,
        "model": getattr(provider, "model", ""),
        "base_url": getattr(provider, "base_url", ""),
    }


class ModelSwitch(BaseModel):
    model: str = Field(min_length=1, max_length=128)


@app.put("/api/v1/llm/model", dependencies=[Depends(require_api_key)])
def switch_model(payload: ModelSwitch):
    """Switch the remote LLM model at runtime (any provider model id)."""
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._\-/:]*", payload.model):
        raise HTTPException(status_code=422, detail="Invalid model id")
    try:
        provider = set_llm_model(payload.model)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"provider": provider.name, "model": provider.model}


@app.post("/api/v1/query", dependencies=[Depends(require_api_key)])
def query(payload: QueryIn):
    hits = store.search(payload.question, top_k=payload.top_k)
    answer = get_provider().generate(payload.question, hits)
    return {
        "answer": answer,
        "provider": get_provider().name,
        "sources": [
            {
                "source": h.chunk.source,
                "chunk_id": h.chunk.chunk_id,
                "score": round(h.score, 4),
                "text": h.chunk.text,
            }
            for h in hits
        ],
    }
