# Security policy

Report vulnerabilities privately via GitHub Security Advisories; please do
not open public issues for unpatched vulnerabilities.

## Posture summary
- Auth: shared `X-API-Key` (constant-time compare). Production
  (`ENVIRONMENT=production`) refuses to start without a ≥32-char `API_KEY`.
  There are no per-user accounts/roles yet — anyone holding the key has full
  ingest/query/delete access. Treat the key accordingly.
- Rate limiting: 120/min global, 30/min queries, 20/min ingest per client IP
  (health-exempt). Behind a proxy that strips client `X-Forwarded-For`,
  spoofing is mitigated; direct exposure trusts the first hop (documented).
- Prompt injection: retrieved chunks and questions are untrusted data —
  delimited in the prompt, output treated as text only. Extractive default
  mode cannot be injected beyond quoting your own documents.
- Uploads: .txt/.md only, 1 MB cap, UTF-8 enforced, source names allowlisted
  (no path traversal; content is indexed in memory/JSON, never written by
  user-supplied filename).
- Secrets: env-only (`API_KEY`, optional `LLM_API_KEY`); `.env` gitignored.
  Rotate anything ever committed. LLM calls go only to `LLM_BASE_URL` with
  your key — document contents are sent there when the LLM provider is on.
- Full checklist: docs/owasp-checklist.md
