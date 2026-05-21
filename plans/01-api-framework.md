# API Framework

## Options

| Option | Strengths | Trade-off |
|---|---|---|
| **FastAPI** | Async-first (critical for LLM streaming & I/O-bound AI calls), Pydantic validation, auto OpenAPI docs, huge ecosystem | Less batteries-included than Django; you assemble pieces |
| **Litestar** | Faster than FastAPI in benchmarks, cleaner DI, better structure for large codebases | Smaller community; fewer examples for AI patterns |
| **Django + DRF** | Mature admin, ORM, auth out of the box | Sync-first (async still second-class); heavier than needed for an API-only service |

## Recommendation: **FastAPI**

Reasoning:
- Async I/O is non-negotiable for an AI API (LLM calls block for seconds — sync workers would tie up threads)
- Pydantic v2 gives schema validation + serialization with one model definition
- Auto-generated OpenAPI docs are a real B2B selling point — partners self-serve integration
- Largest ecosystem of AI examples and middleware

Pick Litestar instead only if the team already knows it and prefers its DI model.
Pick Django only if you specifically want the admin UI for non-API use cases.

## What to set up day one

- Project layout: `app/{api,core,db,services,workers,schemas}/`
- Versioned routes: `/v1/...` from the start (cheap insurance for a B2B API)
- Pydantic `BaseSettings` for env config (no `os.environ.get` scattered around)
- Response models on every endpoint (no leaking ORM objects)
- SSE or WebSocket support for streaming LLM responses
- Health/readiness endpoints (`/healthz`, `/readyz`) for k8s
- Request ID middleware for tracing
