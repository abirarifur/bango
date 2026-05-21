# Project Plan — Overview

Python backend for a B2B AI API, cloud-native, targeting 10k+ users. Workload is mixed (LLM/agent + possibly self-hosted models later), so the stack is chosen for flexibility without over-engineering day one.

## Plan index

1. [API Framework](01-api-framework.md)
2. [Security & Auth](02-security.md)
3. [Database](03-database.md)
4. [Cache & Vector Search](04-cache-vector.md)
5. [Background Jobs](05-background-jobs.md)
6. [AI / LLM Tooling](06-ai-tooling.md)
7. [Observability](07-observability.md)
8. [Deployment & Infra](08-deployment.md)
9. [Dev Tooling](09-dev-tooling.md)
10. [Starter Stack — concrete picks](10-starter-stack.md)
11. [Self-Hosted & Fine-Tuned Models — deferred](11-self-hosted-models.md)

## Constraints driving choices

- **Central auth service (SSO)** → this service validates tokens issued elsewhere; it does **not** own login, password storage, or token issuance. See [02-security.md](02-security.md).
- **B2B API consumer** → token-based access (JWT from central auth, or service tokens); OpenAPI docs matter for partner DX
- **10k+ users, cloud-native** → must autoscale, have real observability, no single-host assumptions
- **Mixed AI workload** → pick layers that don't lock out self-hosted model serving later (e.g. don't pick a framework that can't stream)
- **Python-first** → async throughout to handle LLM I/O efficiently

## How to read these plans

Each layer file lists 2-3 real contenders with the trade-off that matters, then a recommendation. The starter stack file (`10-starter-stack.md`) collapses those into one concrete set of picks to act on.
