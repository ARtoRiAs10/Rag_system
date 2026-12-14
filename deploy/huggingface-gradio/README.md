---
title: RagSystem
emoji: 🔎
colorFrom: indigo
colorTo: purple
sdk: gradio
sdk_version: 6.33.0
app_file: app_gradio.py
python_version: "3.12"
short_description: "RAG demo: ask questions, get cited answers"
pinned: false
license: gpl-3.0
---

# RagSystem 🔎

Ask questions over ingested documents and get **cited answers** grounded in
retrieved text (TF-IDF retrieval + extractive answers by default; optional
OpenRouter LLM via Space secrets).

- **Ask** tab: question → answer + scored sources
- **Add document** tab: paste text or upload `.txt`/`.md`

Sample documents are seeded on startup; the index is ephemeral (resets
when the Space restarts). Source: https://github.com/ARtoRiAs10/Rag_system
(GPL-3.0-or-later) — see its `docs/huggingface-spaces.md` Gradio section.
