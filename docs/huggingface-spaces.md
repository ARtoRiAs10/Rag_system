# Deploying to Hugging Face Spaces (free)

The **all-in-one image** (`Dockerfile.allinone`, also copied to repo-root
`Dockerfile` and `deploy/huggingface/Dockerfile`) runs the FastAPI service
(internal :8000) and the Streamlit UI (public `$PORT`, default 7860 —
HF Spaces' expected port) in one container. That's exactly what a free
Docker Space needs.

## Steps (Web UI + git push)

1. Create the Space at <https://huggingface.co/new-space>:
   - Owner = your username, Space name = e.g. `rag-system`
   - **Space SDK: Docker** (not Gradio/Streamlit — we ship our own container)
   - Visibility: Public (for showcasing) 
2. Get an access token: huggingface.co → avatar → **Settings → Access
   Tokens → New token** (role: **Write**). You'll use it as the git password.
3. Clone the empty Space repo and copy this project's files into it:

   ```bash
   git clone https://huggingface.co/spaces/<YOUR_USERNAME>/rag-system hf-space
   cd hf-space
   cp -r /path/to/Rag_system/* .           # app/, app_streamlit.py, requirements.txt, data/, deploy/
   cp /path/to/Rag_system/Dockerfile .     # root Dockerfile (all-in-one) — MUST be at Space root
   cp /path/to/Rag_system/deploy/huggingface/README.md README.md   # Space README w/ frontmatter
   git add -A && git commit -m "RagSystem Space"
   git push   # username = your HF username, password = the token from step 2
   ```

   (Don't copy `.git/`, `data/index.json`, or `.env` — the Space builds
   from the Dockerfile; sample docs under `data/sample_docs/` DO get copied
   and are seeded on boot.)
4. Wait for the build (Space shows logs; first build installs deps, a few minutes).
5. Optional but recommended — **Settings → Variables and secrets** in the Space:
   - `API_KEY` (secret): protects ingest/query in production mode. For a
     fully open public demo, leave it **unset** (ephemeral index +
     rate limits contain abuse; anyone can play). If set, share the demo
     key in the Space description or visitors can't use it.
   - `OPENROUTER_API_KEY` (secret, optional): enables LLM-synthesized
     answers on `:free` models (default model `openrouter/free`). Free-tier
     rate limits apply; failures fall back to extractive answers.
   - `ENVIRONMENT`: set `production` **only if** `API_KEY` is set (the app
     refuses to start in production without a ≥32-char key, by design).
6. Your public URL: `https://huggingface.co/spaces/<YOUR_USERNAME>/rag-system`
   (plus the direct app subdomain it assigns). Put that link in your GitHub
   README/portfolio.

## Free-tier caveats (honest)

- CPU free Spaces **sleep when idle and can pause**; first load after idle
  takes ~30–60s to wake.
- Filesystem is **ephemeral**: documents ingested via the UI vanish on
  restart (sample docs re-seed automatically — the demo always works).
- 16 GB RAM CPU tier is plenty for this app (API+UI idle ≈ 0.5–0.8 GB).
- Hardware upgrades (GPU/A2) are paid — not needed here; retrieval is
  numpy TF-IDF on CPU.

## Alternative import path

If you'd rather deploy from GitHub directly: HF Spaces can import some
GitHub repos (New Space → "Import from GitHub"). If yours offers it, point
it at this repo, choose Docker SDK, and ensure the root `Dockerfile` +
a frontmatter README (from `deploy/huggingface/README.md`) are used.
The manual git-push path above always works and is what we recommend.

## If your Space UI only offers Static / Gradio (no Docker option)

Some accounts/regions currently show only **Static** and **Gradio** SDKs
when creating a Space. Use the **Gradio variant** — no Docker needed:

1. Create the Space with SDK = **Gradio**.
2. In the Space repo root, place:
   - `deploy/huggingface-gradio/README.md` **as the root `README.md`**
     (its frontmatter sets `sdk: gradio` + `app_file: app_gradio.py`)
   - `deploy/huggingface-gradio/app_gradio.py` (root `app_gradio.py`)
   - `deploy/huggingface-gradio/requirements.txt` (root `requirements.txt`)
   - the **`app/` package** (root `app/`) and **`data/sample_docs/`**
3. Push. HF installs the root requirements and runs `app_gradio.py`.
   The UI uses the retrieval core in-process (same chunking/TF-IDF/
   generation code); sample docs seed on boot; set `OPENROUTER_API_KEY`
   as a Space secret if you want LLM answers (default stays extractive).
   Unlike the Docker path there is no separate API key/rate-limit layer
   in-process — the Space's ephemeral, public-demo scope applies.

Static SDK is not suitable (the app needs a Python backend).
