# Contributing

```bash
python3 -m venv .venv && source .venv/bin/activate   # Python 3.11–3.12
pip install -r requirements-dev.txt
ruff check . && ruff format --check app tests benchmarks
python -m pytest -q --cov=app        # gate: 85%
python benchmarks/bench.py --repeat 5
cp .env.example .env                 # never commit .env
```

Conventions: conventional commits; new endpoints need API tests + a BDD
scenario where behaviour is user-visible; retrieved text is untrusted —
never let model output authorize actions or execute; validate all input at
the boundary (size, type, source-name allowlist); deterministic tests only
(no network — mock LLM transports).
