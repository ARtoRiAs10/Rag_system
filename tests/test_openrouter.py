"""OpenRouter / provider-resolution / runtime model-switch tests."""

import httpx
import pytest

from app.config import settings
from app.generation import OpenAIProvider, get_provider, reset_provider_cache, set_llm_model
from app.store import DocumentStore


@pytest.fixture(autouse=True)
def _reset():
    yield
    reset_provider_cache()


def _hits():
    store = DocumentStore()
    store.add_document("x.md", "retrieval systems rank chunks by similarity")
    return store.search("retrieval", top_k=1)


def test_openrouter_provider_posts_to_openrouter_with_free_model():
    seen = {}

    def handler(request):
        seen["url"] = str(request.url)
        seen["auth"] = request.headers.get("authorization")
        seen["title"] = request.headers.get("x-title")
        import json as _json

        seen["body"] = _json.loads(request.content)
        return httpx.Response(200, json={"choices": [{"message": {"content": "or answer"}}]})

    provider = OpenAIProvider(
        kind="openrouter", api_key="or-key", transport=httpx.MockTransport(handler)
    )
    assert provider.model == "openrouter/free"  # free-tier router default
    assert provider.generate("q?", _hits()) == "or answer"
    assert "openrouter.ai/api/v1/chat/completions" in seen["url"]
    assert seen["auth"] == "Bearer or-key"
    assert seen["title"]  # X-Title attribution header sent
    assert seen["body"]["model"] == "openrouter/free"


def test_any_model_id_can_be_set(monkeypatch):
    provider = OpenAIProvider(kind="openrouter", api_key="k", model="google/gemma-4-31b-it:free")
    bodies = []
    provider._transport = httpx.MockTransport(
        lambda req: (
            bodies.append(req.content),
            httpx.Response(200, json={"choices": [{"message": {"content": "ok"}}]}),
        )[1]
    )
    provider.generate("q?", _hits())
    assert "google/gemma-4-31b-it:free" in bodies[0].decode()


def test_resolution_prefers_openrouter_key(monkeypatch):
    monkeypatch.setattr(settings, "LLM_PROVIDER", "")
    monkeypatch.setattr(settings, "OPENROUTER_API_KEY", "or-key")
    monkeypatch.setattr(settings, "LLM_API_KEY", "")
    monkeypatch.setattr(settings, "LLM_MODEL", "")
    reset_provider_cache()
    provider = get_provider()
    assert provider.name == "openrouter:openrouter/free"


def test_resolution_openai_fallback(monkeypatch):
    monkeypatch.setattr(settings, "LLM_PROVIDER", "")
    monkeypatch.setattr(settings, "OPENROUTER_API_KEY", "")
    monkeypatch.setattr(settings, "LLM_API_KEY", "sk-x")
    monkeypatch.setattr(settings, "LLM_MODEL", "")
    reset_provider_cache()
    assert get_provider().name.startswith("openai:")


def test_resolution_explicit_extractive_wins(monkeypatch):
    monkeypatch.setattr(settings, "LLM_PROVIDER", "extractive")
    monkeypatch.setattr(settings, "OPENROUTER_API_KEY", "or-key")
    reset_provider_cache()
    assert get_provider().name == "extractive"


def test_runtime_model_switch_via_endpoint(client, monkeypatch):
    monkeypatch.setattr(settings, "LLM_PROVIDER", "openrouter")
    monkeypatch.setattr(settings, "OPENROUTER_API_KEY", "or-key")
    monkeypatch.setattr(settings, "LLM_MODEL", "")
    reset_provider_cache()
    r = client.put("/api/v1/llm/model", json={"model": "meta/muse-ember-1.1:free"})
    assert r.status_code == 200
    assert r.json()["model"] == "meta/muse-ember-1.1:free"
    cfg = client.get("/api/v1/llm/config").json()
    assert cfg["provider"] == "openrouter:meta/muse-ember-1.1:free"
    assert cfg["base_url"] == "https://openrouter.ai/api/v1"


def test_model_switch_rejected_when_extractive(client, monkeypatch):
    monkeypatch.setattr(settings, "LLM_PROVIDER", "extractive")
    reset_provider_cache()
    assert client.put("/api/v1/llm/model", json={"model": "anything"}).status_code == 400


def test_model_switch_validates_id(client, monkeypatch):
    monkeypatch.setattr(settings, "LLM_PROVIDER", "openrouter")
    monkeypatch.setattr(settings, "OPENROUTER_API_KEY", "or-key")
    reset_provider_cache()
    assert client.put("/api/v1/llm/model", json={"model": "../evil"}).status_code == 422


def test_set_llm_model_raises_for_extractive(monkeypatch):
    monkeypatch.setattr(settings, "LLM_PROVIDER", "extractive")
    reset_provider_cache()
    with pytest.raises(ValueError, match="no remote LLM provider"):
        set_llm_model("some/model:free")
