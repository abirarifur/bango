# Starter Stack — concrete picks

The single concrete set of choices to act on. Collapses the comparative plans into one stack.

## The stack

| Layer | Pick |
|---|---|
| **Language / runtime** | Python 3.12 |
| **API framework** | FastAPI |
| **ASGI server** | Uvicorn (with `--workers`) |
| **Config** | `pydantic-settings` |
| **Auth (user)** | JWT validation via JWKS from central auth service (`python-jose[cryptography]` or `PyJWT[crypto]`) |
| **Auth (M2M)** | OAuth2 client-credentials via central auth (preferred); local API keys only if central auth doesn't yet support M2M |
| **Authorization** | Scopes from token claims + resource-level checks in handlers |
| **Revocation** | Short token TTL primary; Redis deny-list (jti) if immediate revocation needed |
| **Rate limiting** | `slowapi` + Redis |
| **Database** | PostgreSQL 16 + `pgvector` extension |
| **DB driver / ORM** | `asyncpg` + SQLAlchemy 2.0 async |
| **Migrations** | Alembic |
| **Connection pool** | PgBouncer (transaction mode) |
| **Cache / queue backend** | Redis 7 |
| **Vector search** | pgvector (in same Postgres) |
| **Background jobs** | arq (start); Temporal later for agent workflows |
| **LLM SDK** | `openai` only (single SDK day-one, wrapped behind `LLMClient`) |
| **LLM observability** | Langfuse (self-host or cloud) |
| **Logs** | `structlog` → JSON → cloud log sink |
| **Metrics** | `prometheus-fastapi-instrumentator` → Prometheus → Grafana |
| **Traces** | OpenTelemetry → Tempo/Jaeger |
| **Errors** | Sentry |
| **Secrets** | AWS Secrets Manager / GCP Secret Manager |
| **Package manager** | `uv` |
| **Lint / format** | `ruff` |
| **Type check** | `mypy` strict |
| **Tests** | `pytest` + `pytest-asyncio` + `testcontainers` |
| **Pre-commit** | ruff, mypy, gitleaks |
| **Container** | Docker (multi-stage, `uv sync --frozen`) |
| **Deploy target** | Cloud Run or ECS Fargate to start; k8s when GPU needs arise |
| **CI/CD** | GitHub Actions → registry → cloud deploy |
| **Infra-as-code** | Terraform |

## Initial dependencies (`pyproject.toml` sketch)

```toml
[project]
name = "bango"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
  "fastapi>=0.115",
  "uvicorn[standard]>=0.32",
  "pydantic>=2.9",
  "pydantic-settings>=2.6",
  "sqlalchemy[asyncio]>=2.0",
  "asyncpg>=0.30",
  "alembic>=1.13",
  "redis>=5.2",
  "arq>=0.26",
  "httpx>=0.27",  # also used for JWKS fetch from central auth
  "python-jose[cryptography]>=3.3",  # JWT validation against central auth JWKS
  "slowapi>=0.1.9",
  "structlog>=24.4",
  "opentelemetry-api>=1.27",
  "opentelemetry-instrumentation-fastapi>=0.48b0",
  "prometheus-fastapi-instrumentator>=7.0",
  "sentry-sdk[fastapi]>=2.18",
  "openai>=1.54",
  "pgvector>=0.3",
]

[dependency-groups]
dev = [
  "ruff>=0.7",
  "mypy>=1.13",
  "pytest>=8.3",
  "pytest-asyncio>=0.24",
  "testcontainers>=4.8",
  "pip-audit>=2.7",
]
```

(Versions are guidance; let `uv lock` pick the exact set.)

## Bootstrap order

1. `uv init` + initial `pyproject.toml` + project skeleton (`app/`, `tests/`)
2. FastAPI app factory + `/healthz`, `/readyz`, request-ID middleware
3. Pydantic settings + `.env.example`
4. Docker + docker-compose (Postgres + Redis + app)
5. SQLAlchemy + Alembic + first migration (tenants, local resource tables — no users/passwords; identity comes from central auth)
6. Auth: JWKS client + JWT validation middleware, `Principal` dependency, scope-based `require_scope(...)` helper
7. Rate limiting middleware (keyed on principal, not IP)
8. structlog + OpenTelemetry + Sentry wiring
9. `LLMClient` interface + `OpenAIClient` implementation; first real endpoint (e.g. `/v1/completions`) calling OpenAI, with cost + token logging
10. arq worker for one async job (e.g. webhook delivery)
11. GitHub Actions: lint, type, test, build, push
12. Deploy to Cloud Run / Fargate
13. Langfuse integration on LLM calls
14. (Later, when RAG lands) Add pgvector + OpenAI embeddings endpoint

## What to defer until you actually need it

- Temporal (until you have multi-step workflows)
- Dedicated vector DB (until pgvector hurts)
- Kubernetes (until Cloud Run/Fargate can't keep up or you need GPUs)
- Multi-region (until you have customers asking)
- Service decomposition / microservices (start as a modular monolith)
