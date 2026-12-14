"""Unit tests: chunking, TF-IDF embeddings, store persistence, generation."""

import httpx
import pytest

from app.chunking import split_text
from app.embeddings import TfidfIndex, tokenize
from app.generation import ExtractiveProvider, OpenAIProvider
from app.store import DocumentStore


def test_tokenize_lowercases_and_filters_short_tokens():
    assert tokenize("Hello, WORLD! a an the") == ["hello", "world", "an", "the"]


def test_split_text_empty_and_short():
    assert split_text("   ") == []
    assert split_text("hello world") == ["hello world"]


def test_split_text_overlap_window():
    text = "0123456789" * 5
    chunks = split_text(text, chunk_size=20, overlap=5)
    assert chunks[0] == text[:20]
    assert chunks[1] == text[15:35]
    assert all(len(c) <= 20 for c in chunks)


@pytest.mark.parametrize(
    "kw", [{"chunk_size": 0}, {"chunk_size": 10, "overlap": 10}, {"chunk_size": 10, "overlap": -1}]
)
def test_split_text_rejects_bad_params(kw):
    with pytest.raises(ValueError):
        split_text("some text here", **kw)


def test_tfidf_ranks_relevant_doc_first():
    idx = TfidfIndex()
    idx.fit(["cats and dogs are animals", "stock markets and bonds finance"])
    q = idx.embed_query("animals cats")
    scores = idx.matrix @ q
    assert scores[0] > scores[1]
    assert idx.vocab_size >= 5


def test_store_add_search_delete():
    store = DocumentStore(chunk_size=50, overlap=10)
    info = store.add_document("animals.md", "cats and dogs are domestic animals " * 4)
    assert info["n_chunks"] >= 2
    hits = store.search("domestic animals", top_k=2)
    assert hits and hits[0].chunk.source == "animals.md"
    assert store.delete_document(info["doc_id"]) is True
    assert store.search("domestic animals") == []
    assert store.delete_document(info["doc_id"]) is False


def test_store_persistence_roundtrip(tmp_path):
    store = DocumentStore()
    store.add_document("a.md", "persisted content about persistent storage systems")
    path = str(tmp_path / "index.json")
    store.save(path)
    restored = DocumentStore()
    assert restored.load(path) == 1
    assert restored.search("persistent storage")[0].chunk.source == "a.md"
    assert restored.load(str(tmp_path / "missing.json")) == 0


def test_extractive_provider_no_context():
    assert "don't have relevant context" in ExtractiveProvider().generate("q?", [])


def test_openai_provider_uses_mock_transport():
    def handler(request):
        assert request.url.path.endswith("/chat/completions")
        return httpx.Response(200, json={"choices": [{"message": {"content": "mocked answer"}}]})

    provider = OpenAIProvider(transport=httpx.MockTransport(handler))
    store = DocumentStore()
    store.add_document("x.md", "some context about retrieval systems")
    hits = store.search("retrieval", top_k=1)
    assert provider.generate("what?", hits) == "mocked answer"


def test_openai_provider_falls_back_on_error():
    def handler(request):
        return httpx.Response(500, json={"error": "boom"})

    provider = OpenAIProvider(transport=httpx.MockTransport(handler))
    store = DocumentStore()
    store.add_document("x.md", "some context about retrieval systems")
    hits = store.search("retrieval", top_k=1)
    assert "x.md" in provider.generate("what?", hits)  # extractive fallback
