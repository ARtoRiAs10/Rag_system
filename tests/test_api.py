"""API integration tests (auth, validation, upload, rate limiting)."""

import pytest

from app.config import settings

RAG_TEXT = (
    "Retrieval augmented generation combines search with a language model. "
    "Chunks are embedded and ranked by cosine similarity, then the model "
    "answers using only the retrieved context and cites its sources."
)


def _add(client, source="rag.md", text=RAG_TEXT):
    return client.post("/api/v1/documents", json={"source": source, "text": text})


def test_health_is_public(anon_client):
    r = anon_client.get("/health")
    assert r.status_code == 200 and r.json()["status"] == "healthy"


def test_anonymous_requests_are_401_when_key_set(anon_client):
    assert (
        anon_client.post("/api/v1/documents", json={"source": "a.md", "text": "x"}).status_code
        == 401
    )
    assert anon_client.post("/api/v1/query", json={"question": "q?"}).status_code == 401
    assert anon_client.get("/api/v1/documents").status_code == 401


def test_wrong_api_key_is_401(anon_client):
    r = anon_client.get("/api/v1/documents", headers={"X-API-Key": "wrong-key"})
    assert r.status_code == 401


def test_ingest_and_query_with_citation(client):
    assert _add(client).status_code == 201
    r = client.post("/api/v1/query", json={"question": "how does retrieval work?"})
    assert r.status_code == 200
    body = r.json()
    assert body["sources"] and body["sources"][0]["source"] == "rag.md"
    assert "rag.md" in body["answer"]


def test_query_without_context_is_honest(client):
    r = client.post("/api/v1/query", json={"question": "quantum chromodynamics lattice?"})
    assert "don't have relevant context" in r.json()["answer"]


def test_list_and_delete_document(client):
    doc_id = _add(client).json()["doc_id"]
    assert client.get("/api/v1/documents").json()["documents"]
    assert client.delete(f"/api/v1/documents/{doc_id}").status_code == 204  # noqa: E501
    assert client.delete(f"/api/v1/documents/{doc_id}").status_code == 404
    assert client.get("/api/v1/documents").json()["documents"] == []


@pytest.mark.parametrize("source", ["../evil.md", "a/b.md", "", "x" * 200])
def test_invalid_source_rejected(client, source):
    assert _add(client, source=source).status_code == 422


def test_empty_text_rejected(client):
    assert client.post("/api/v1/documents", json={"source": "a.md", "text": "   "}).status_code in (
        422,
    )


def test_oversized_text_is_413(client, monkeypatch):
    monkeypatch.setattr(settings, "MAX_TEXT_CHARS", 10)
    assert _add(client, text="x" * 50).status_code == 413


def test_upload_text_file(client):
    r = client.post(
        "/api/v1/documents/upload",
        files={"file": ("notes.txt", b"Ocean currents move warm water.", "text/plain")},
    )
    assert r.status_code == 201
    assert r.json()["source"] == "notes.txt"


def test_upload_rejects_binary(client):
    r = client.post(
        "/api/v1/documents/upload",
        files={"file": ("x.bin", b"\xff\xd8\xff binary", "application/octet-stream")},
    )
    assert r.status_code == 400


def test_upload_rejects_wrong_content_type(client):
    r = client.post(
        "/api/v1/documents/upload",
        files={"file": ("x.png", b"pngbytes", "image/png")},
    )
    assert r.status_code == 415


def test_query_rate_limit_returns_429(client, monkeypatch):
    monkeypatch.setattr(settings, "RATE_LIMIT_ENABLED", True)
    statuses = [
        client.post("/api/v1/query", json={"question": "q?"}).status_code for _ in range(35)
    ]
    assert 429 in statuses, statuses


def test_top_k_bounds(client):
    assert client.post("/api/v1/query", json={"question": "q?", "top_k": 99}).status_code == 422


def test_seed_sample_docs_on_startup(client, monkeypatch, tmp_path):
    from fastapi.testclient import TestClient as RawClient

    import app.main as main_mod
    from app.main import app

    monkeypatch.setattr(settings, "SEED_SAMPLE_DOCS", True)
    monkeypatch.setattr(main_mod, "INDEX_PATH", str(tmp_path / "no-index.json"))
    with RawClient(app, raise_server_exceptions=False):
        health = client.get("/health").json()
    assert health["documents"] >= 4
