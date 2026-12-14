"""Gradio UI for RagSystem (Hugging Face Spaces, Gradio SDK).

Single-process variant of the Streamlit UI: uses the retrieval core
(app.store / app.generation) directly, so a Gradio Space needs no
separate API container. On HF, copy this file + the `app/` package +
`data/sample_docs/` to the Space root (see docs/huggingface-spaces.md).

Run locally:  python deploy/huggingface-gradio/app_gradio.py
"""
from __future__ import annotations

import glob
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import gradio as gr
import spaces  # noqa: E402  (ZeroGPU runtime; must precede any GPU-touching import)

from app.generation import get_provider
from app.store import DocumentStore

store = DocumentStore()


@spaces.GPU(duration=1)
def _noop():
    # ZeroGPU requires >= 1 decorated function; this Space does no GPU work
    # (TF-IDF on CPU), so nothing ever requests a GPU and no quota is burned.
    pass


def _seed() -> None:
    here = os.path.dirname(os.path.abspath(__file__))
    for candidate in ("data/sample_docs", os.path.join(here, "..", "data", "sample_docs")):
        files = sorted(glob.glob(os.path.join(candidate, "*.md")))
        if files:
            for path in files:
                with open(path, encoding="utf-8") as f:
                    store.add_document(os.path.basename(path), f.read())
            return


_seed()


def ask(question: str):
    hits = store.search(question or "", top_k=3)
    answer = get_provider().generate(question or "", hits)
    sources = "\n\n".join(
        f"**{h.chunk.source}** (score {h.score:.3f})\n\n{h.chunk.text}" for h in hits
    ) or "_No matching chunks._"
    return answer, sources


def add_document(source: str, text: str) -> str:
    if not source.strip() or not text.strip():
        return "Source and text are both required."
    info = store.add_document(source.strip(), text)
    return f"Ingested {info['n_chunks']} chunk(s) from {info['source']}."


def upload_document(file) -> str:
    if file is None:
        return "No file selected."
    path = file.name if hasattr(file, "name") else str(file)
    if len(open(path, "rb").read()) > 1_000_000:
        return "File too large (1 MB limit)."
    with open(path, encoding="utf-8", errors="strict") as f:
        text = f.read()
    info = store.add_document(os.path.basename(path), text)
    return f"Uploaded {os.path.basename(path)}: {info['n_chunks']} chunk(s)."


with gr.Blocks(title="RagSystem") as demo:
    gr.Markdown(
        "# 🔎 RagSystem\n"
        "Ask questions over ingested documents — answers cite their sources."
    )
    with gr.Tab("Ask"):
        question = gr.Textbox(label="Question", lines=2)
        answer_box = gr.Markdown(label="Answer")
        sources_box = gr.Markdown(label="Sources")
        gr.Button("Ask", variant="primary").click(ask, question, [answer_box, sources_box])
    with gr.Tab("Add document"):
        source_box = gr.Textbox(label="Source name", value="my-doc.md")
        text_box = gr.Textbox(label="Text", lines=8)
        add_status = gr.Markdown()
        gr.Button("Ingest").click(add_document, [source_box, text_box], add_status)
        upload_box = gr.File(label="…or upload a .txt/.md file", file_types=[".txt", ".md"])
        upload_status = gr.Markdown()
        gr.Button("Upload").click(upload_document, upload_box, upload_status)

if __name__ == "__main__":
    demo.launch()
