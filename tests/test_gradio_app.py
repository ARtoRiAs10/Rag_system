"""Gradio UI function smoke tests (HF Spaces Gradio variant)."""
import importlib.util
import os

import pytest

pytest.importorskip("gradio")

_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "deploy", "huggingface-gradio", "app_gradio.py",
)
_spec = importlib.util.spec_from_file_location("app_gradio", _PATH)
gradio_app = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gradio_app)


def test_gradio_ask_returns_cited_answer():
    answer, sources = gradio_app.ask("how does retrieval augmented generation work?")
    assert "rag-basics.md" in sources
    assert answer  # extractive in tests (conftest forces LLM_PROVIDER=extractive)


def test_gradio_add_document_then_ask():
    status = gradio_app.add_document("zebras.md", "Zebras stripes help camouflage in grass.")
    assert "Ingested" in status
    _answer, sources = gradio_app.ask("why do zebras have stripes?")
    assert "zebras.md" in sources
