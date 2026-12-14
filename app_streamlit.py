"""Streamlit UI for RagSystem (talks to the FastAPI service over HTTP).

Run:  streamlit run app_streamlit.py
Env:  API_BASE_URL (default http://localhost:8000), RAG_API_KEY (optional)
"""

import os

import httpx
import streamlit as st

API_BASE_URL = os.environ.get("API_BASE_URL", "http://localhost:8000").rstrip("/")

st.set_page_config(page_title="RagSystem", layout="wide")
st.title("RagSystem")
st.caption("Ask questions over ingested documents. Answers cite their sources.")

api_key = st.sidebar.text_input("API key (if required)", type="password")
headers = {"X-API-Key": api_key} if api_key else {}


def call(method: str, path: str, **kw):
    try:
        resp = httpx.request(method, f"{API_BASE_URL}{path}", headers=headers, timeout=30, **kw)
        resp.raise_for_status()
        return resp.json() if resp.content else {}
    except httpx.HTTPStatusError as exc:
        st.error(f"API error {exc.response.status_code}: {exc.response.text[:300]}")
        return None
    except httpx.HTTPError as exc:
        st.error(f"Cannot reach API at {API_BASE_URL}: {exc}")
        return None


tab_ask, tab_add = st.tabs(["Ask", "Add document"])

with tab_ask:
    question = st.text_input("Question")
    if st.button("Ask") and question:
        data = call("POST", "/api/v1/query", json={"question": question, "top_k": 3})
        if data:
            st.markdown(data["answer"])
            for src in data.get("sources", []):
                with st.expander(f"{src['source']} (score {src['score']})"):
                    st.write(src["text"])

with tab_add:
    source = st.text_input("Source name", value="my-doc.md")
    text = st.text_area("Text", height=200)
    if st.button("Ingest") and text:
        data = call("POST", "/api/v1/documents", json={"source": source, "text": text})
        if data:
            st.success(f"Ingested {data.get('n_chunks')} chunk(s) from {data.get('source')}")
    uploaded = st.file_uploader("…or upload a .txt/.md file", type=["txt", "md"])
    if uploaded is not None and st.button("Upload"):
        data = call(
            "POST",
            "/api/v1/documents/upload",
            files={"file": (uploaded.name, uploaded.getvalue(), uploaded.type or "text/plain")},
        )
        if data:
            st.success(f"Uploaded {uploaded.name}: {data.get('n_chunks')} chunk(s)")

status = call("GET", "/health")
if status:
    st.sidebar.success(
        f"API healthy — {status.get('documents', '?')} docs, {status.get('chunks', '?')} chunks"
    )
