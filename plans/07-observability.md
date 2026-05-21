# Observability

At 10k+ users, "we'll add logging later" guarantees an outage you can't debug. Wire all three pillars from day one.

## Logs

- **`structlog`** for structured logging — JSON output in production, human-friendly in dev
- Every log line carries: `request_id`, `tenant_id`, `user_id`, `route`, `latency_ms`
- Ship to **Loki**, **CloudWatch**, or **Datadog Logs**
- No PII in logs — scrub or hash before emitting
- Log levels disciplined: INFO for normal flow, WARN for recoverable, ERROR for unexpected

## Metrics

- **Prometheus** + **`prometheus-fastapi-instrumentator`** → **Grafana** dashboards
- Standard golden signals: request rate, error rate, latency (p50/p95/p99), saturation
- AI-specific metrics: tokens per request, cost per request, cache hit ratio, provider latency, queue depth
- Per-tenant metrics (labeled) — needed for noisy-neighbor diagnosis

## Traces

- **OpenTelemetry** — auto-instrument FastAPI, SQLAlchemy, `httpx`, Redis
- Backend: **Tempo** (self-host) / **Jaeger** / **Datadog APM**
- Propagate trace context into background jobs so async work shows up in the same trace
- Sample aggressively (1-10%) in prod, 100% in staging

## LLM-specific observability

See [06-ai-tooling.md](06-ai-tooling.md). **Langfuse** or **Phoenix** for prompt/response traces, token counts, cost — these aren't visible at the HTTP layer.

## Errors

- **Sentry** for exception aggregation
- Tag errors with tenant + release; alert on new error fingerprints
- Capture breadcrumbs (recent log lines) with each error

## Alerts

- Tie alerts to user-visible symptoms, not infrastructure noise:
  - "p95 latency > X for 5 min"
  - "5xx rate > 1% for 5 min"
  - "Job queue depth > N for 10 min"
  - "Daily LLM cost > $X"
- Page on real outages, ticket on degradation, ignore the rest

## Dashboards to build day one

1. **API health** — request rate, error rate, latency by route
2. **AI cost & usage** — tokens, cost, requests per provider, per tenant
3. **Background jobs** — queue depth, latency, success rate, DLQ size
4. **Database** — connections, slow queries, replication lag if applicable
5. **Cache** — hit ratio, memory, eviction rate
