#!/bin/sh
# All-in-one entrypoint: FastAPI (internal) + Streamlit (public $PORT).
# For single-container free hosts (HF Spaces Docker, Cloud Run single service).
set -eu
export API_BASE_URL="${API_BASE_URL:-http://localhost:8000}"
export DATA_DIR="${DATA_DIR:-/app/data}"
export SEED_SAMPLE_DOCS="${SEED_SAMPLE_DOCS:-true}"

python3 -m uvicorn app.main:app --host 127.0.0.1 --port 8000 &
API_PID=$!
trap 'kill $API_PID 2>/dev/null || true' EXIT INT TERM

i=0
while [ $i -lt 30 ]; do
  if python3 -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)" 2>/dev/null; then
    break
  fi
  i=$((i + 1))
  sleep 1
done

exec python3 -m streamlit run app_streamlit.py \
  --server.address=0.0.0.0 \
  --server.port="${PORT:-7860}" \
  --server.headless=true \
  --browser.gatherUsageStats=false
