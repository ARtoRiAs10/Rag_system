---
title: RagSystem
emoji: 🔎
colorFrom: indigo
colorTo: purple
sdk: docker
app_port: 7860
pinned: false
license: gpl-3.0
---

# RagSystem 🔎

Ask questions over ingested documents and get **cited answers** grounded in
retrieved text. Built with FastAPI (TF-IDF retrieval, offline by default)
+ Streamlit UI in a single container.

- **Ask** tab: natural-language question → answer + scored sources
- **Add document** tab: paste text or upload `.txt` / `.md` (rate-limited)

Demo mode: sample documents are seeded on boot; the index is ephemeral
(it resets when the Space restarts). Optional LLM answers via OpenRouter
are configured by the Space owner (see the repo's docs/deployment.md).

Source: https://github.com/ARtoRiAs10/Rag_system (GPL-3.0-or-later)
