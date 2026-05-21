# Background Jobs

Critical for an AI API. Long inference, batch embeddings, webhook delivery, scheduled re-indexing — none of these should block an HTTP request.

## Options

| Option | Strengths | Trade-off |
|---|---|---|
| **arq** (recommended for FastAPI) | Async-native, lightweight, Redis-backed, fits async codebase naturally | Smaller community than Celery |
| **Celery + Redis/RabbitMQ** | Mature, battle-tested, huge ecosystem of integrations | Sync-Python roots; async support is awkward |
| **Temporal** | Durable workflows, retries, replay — perfect for multi-step agent runs that must survive crashes | Operational complexity (run a Temporal cluster) |
| **Dramatiq** | Simpler than Celery, good middleware story | Sync-first like Celery |

## Recommendation

- **arq** for typical jobs (send a webhook, generate embeddings, run a single LLM call async)
- **Temporal** if you build agentic workflows with many steps that need durability — e.g. "research → draft → review → publish" where each step can fail or be retried

You can run both: arq for simple, Temporal for orchestrated workflows.

## Job design rules

- **Idempotency** is mandatory — every job must handle being run twice (dedupe key or upsert)
- **Timeouts** on every job — runaway LLM calls or stuck HTTP requests must be killable
- **Retries with backoff** — exponential, capped, with a dead-letter queue for poison messages
- **Visibility:** every job logs with its job ID + tenant ID; dashboard shows queue depth, failure rate, p95 latency

## Specific patterns for AI

- **Streaming responses to clients:** SSE/WebSocket from the API; do not block the worker on the client
- **Long inference:** API returns `202 Accepted` + job ID; client polls or subscribes to a webhook
- **Batch embeddings:** worker pulls from queue, chunks, calls provider, writes to pgvector
- **Webhook delivery:** signed payloads, retry with backoff, log delivery attempts
