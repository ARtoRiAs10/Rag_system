# check=skip=JSONArgsRecommended
# Single-container deployment (API + Streamlit UI) for free-tier hosts that
# run ONE container: Hugging Face Spaces (Docker SDK, port 7860),
# Google Cloud Run, Render, Fly.io.
FROM python:3.12-slim AS runtime
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PORT=7860
WORKDIR /app
COPY requirements.txt ./
RUN pip install -r requirements.txt streamlit==1.68.0
COPY app/ ./app/
COPY app_streamlit.py ./
COPY data/sample_docs/ ./data/sample_docs/
COPY deploy/all-in-one-entrypoint.sh ./entrypoint.sh
RUN useradd --create-home --uid 10001 appuser \
    && mkdir -p /app/data && chown -R appuser:appuser /app/data \
    && chmod +x entrypoint.sh
USER appuser
VOLUME ["/app/data"]
EXPOSE 7860
HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
    CMD python3 -c 'import os,urllib.request; urllib.request.urlopen("http://localhost:%s/healthz" % os.environ.get("PORT", 7860), timeout=4)'
ENTRYPOINT ["./entrypoint.sh"]
