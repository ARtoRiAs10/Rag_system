import os

os.environ.setdefault("JWT_SECRET", "unused")  # (no JWT in this service)
os.environ.setdefault("API_KEY", "test-api-key-that-is-at-least-32-chars")
os.environ.setdefault("RATE_LIMIT_ENABLED", "false")
os.environ.setdefault("PERSIST_INDEX", "false")
# Hermetic tests: never call a real LLM provider (sandbox/CI env may carry
# real OPENROUTER_API_KEY/LLM_API_KEY values). Provider tests monkeypatch
# settings attributes explicitly instead.
os.environ.pop("OPENROUTER_API_KEY", None)
os.environ.pop("LLM_API_KEY", None)
os.environ.setdefault("LLM_PROVIDER", "extractive")

import pytest
from fastapi.testclient import TestClient

from app.main import app, store

TEST_KEY = os.environ["API_KEY"]


@pytest.fixture(autouse=True)
def reset_store():
    for doc in list(store.list_documents()):
        store.delete_document(doc["doc_id"])
    yield
    for doc in list(store.list_documents()):
        store.delete_document(doc["doc_id"])


@pytest.fixture()
def client():
    return TestClient(app, headers={"X-API-Key": TEST_KEY}, raise_server_exceptions=False)


@pytest.fixture()
def anon_client():
    return TestClient(app, raise_server_exceptions=False)
