"""BDD steps for tests/rag.feature."""

import pytest
from pytest_bdd import given, parsers, scenario, then, when

from tests.conftest import TEST_KEY  # noqa: F401  (ensures env/conftest loaded consistently)

RAG_TEXT = (
    "Retrieval augmented generation combines search with a language model. "
    "Chunks are embedded and ranked by cosine similarity."
)


@pytest.fixture
def ctx():
    return {}


@scenario("rag.feature", "Answer cites the ingested source")
def test_bdd_cites():
    pass


@scenario("rag.feature", "Unknown questions get an honest no-context answer")
def test_bdd_no_context():
    pass


@scenario("rag.feature", "Unauthenticated requests are rejected")
def test_bdd_unauthenticated():
    pass


@given("a document about retrieval augmented generation")
def _doc(ctx, client):
    r = client.post("/api/v1/documents", json={"source": "rag.md", "text": RAG_TEXT})
    assert r.status_code == 201


@when(parsers.parse('I ask "{question}"'))
def _ask(ctx, client, question):
    ctx["resp"] = client.post("/api/v1/query", json={"question": question})


@when("an anonymous client lists documents")
def _anon_list(ctx, anon_client):
    ctx["resp"] = anon_client.get("/api/v1/documents")


@then("the answer cites that document as a source")
def _cites(ctx):
    body = ctx["resp"].json()
    assert body["sources"] and body["sources"][0]["source"] == "rag.md"
    assert "rag.md" in body["answer"]


@then("the answer says there is no relevant context")
def _no_context(ctx):
    assert "don't have relevant context" in ctx["resp"].json()["answer"]


@then("the response is 401")
def _r401(ctx):
    assert ctx["resp"].status_code == 401
