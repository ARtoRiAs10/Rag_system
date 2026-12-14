# OWASP checklist — RagSystem

Checked 2026-12-14 (OWASP Top 10 2021). ✅ addressed · ⚠️ partial · N/A.

## A01 Broken Access Control
| API key required on all but /health (when configured); production fail-fast without one | ✅ | `app/security.py`, config validator, auth tests (401 anon/wrong key) |
| Single shared key = no per-user authz/roles | ⚠️ | Known v1 limit (AUDIT); add user accounts/roles before multi-tenant use |
| Source-name traversal | ✅ | Allowlist regex + `..` rejection; upload filename reduced to basename then allowlisted |

## A02 Cryptographic Failures
| Secrets env-only, never committed | ✅ | `.env` gitignored; `.env.example` placeholders; key compared with `hmac.compare_digest` |
| TLS | ⚠️ | Terminated by your platform/reverse proxy (compose binds localhost); set HTTPS in front for real deployments |

## A03 Injection
| Prompt injection (LLM mode) | ✅ | Delimited untrusted context + system-prompt instruction hierarchy; extractive default cannot follow instructions |
| SQLi / command injection | ✅ N/A | No SQL, no shell calls with user input |
| XSS (Streamlit UI) | ✅ | Answers rendered as markdown text from *your own* indexed docs via Streamlit (escapes HTML by default); no raw-HTML sinks |

## A04 Insecure Design
| Abuse controls | ✅ | Rate limits (global/query/ingest), 200k-char text cap, 1 MB upload cap, top_k ≤ 10, question ≤ 1000 chars |
| Hallucinated authority | ✅ | No-context honesty path (BDD-tested); every answer carries scored sources |

## A05 Security Misconfiguration
| Docs in production | ✅ | `/docs` disabled when ENVIRONMENT=production |
| Containers | ✅ | Non-root users, pinned slim bases, healthchecks; compose ports localhost-only |
| CORS | ✅ | Explicit allowlist (localhost UI origins), no credentials |

## A06 Vulnerable Components
| pip-audit (strict) in CI | ✅ clean at build time | Dependabot weekly (pip/docker/actions) |
| Base images | ⚠️ | Tag-pinned (`python:3.12-slim`); pin digests for stricter prod |

## A07 Identification & Authentication Failures
| Brute-force on API key | ⚠️ | Rate-limited at IP level; key is high-entropy when generated (`openssl rand -hex 32`). No lockout/user accounts (v1 scope) |

## A08 Software & Data Integrity Failures
| Index persistence integrity | ✅ | Atomic tmp+rename writes; corrupt/missing index rebuilds empty (logged) |
| LLM output integrity | ✅ | Treated as display text only; never executed, never trusted for authZ |
| CI integrity | ✅ | Least-privilege `permissions: contents: read`; Dependabot |

## A09 Security Logging & Monitoring Failures
| Structured logs | ✅ | JSON logging in API; ingest/query/delete are observable via logs + health stats |
| Alerting | ⚠️ | Platform scope (health endpoint exposed for your monitor/uptime checks) |

## A10 SSRF
| Outbound calls | ⚠️ | Only the optional LLM provider calls `LLM_BASE_URL` (operator-configured, not user input); upload/ingest paths make no outbound calls |
