# Deployment & Infra

## Container

- **Docker** with multi-stage builds — separate build deps from runtime
- Base image: `python:3.12-slim` (or 3.13 once stable in your distro)
- Install with **`uv`** inside the image — 5-10× faster than pip, reproducible via `uv.lock`
- Non-root user inside container
- Health check endpoint hit by orchestrator

Skeleton:
```dockerfile
FROM python:3.12-slim AS builder
RUN pip install uv
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev

FROM python:3.12-slim
WORKDIR /app
COPY --from=builder /app/.venv /app/.venv
COPY app ./app
ENV PATH="/app/.venv/bin:$PATH"
USER 1000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

## App server

- **Uvicorn** with `--workers N` (CPU count × 1-2)
- Behind a reverse proxy / LB that terminates TLS
- For long streaming responses: keep-alive timeouts long enough on every hop (LB → ingress → uvicorn)

## Orchestration

| Target | When to pick |
|---|---|
| **Cloud Run** (GCP) / **App Runner** (AWS) | Simplest. Scale-to-zero, autoscaling, no cluster ops. Good up to moderate scale. |
| **ECS Fargate** | AWS-native, serverless containers, good for steady workloads |
| **Kubernetes** (EKS/GKE) | When you need GPU workloads, complex networking, or already have a platform team |

Recommendation: **start on Cloud Run or ECS Fargate**. Move to k8s only when you need it — usually when GPU model serving lands.

## API gateway

- Cloud LB (ALB/Cloud Load Balancing) for routing + TLS
- **Kong** or **Envoy** if you need API-key validation, rate-limit, request transformation at the edge
- For B2B: gateway also handles per-customer rate limits and quota enforcement

## CI/CD

- **GitHub Actions** workflow:
  1. Lint (ruff), type-check (mypy), test (pytest with testcontainers)
  2. Build Docker image, push to ECR/GAR
  3. Deploy via ArgoCD (k8s) or `gcloud run deploy` / `aws ecs update-service`
- Promote the **same image** through environments (dev → staging → prod) — never rebuild per env
- Migrations run as a separate step before app rollout, with a manual approval gate for prod

## Environments

- `local` → docker-compose with Postgres + Redis + the app
- `dev` → ephemeral, auto-deployed from main
- `staging` → mirror of prod, runs full eval suite
- `prod` → manual promotion, blue/green or canary

## Secrets

- Pull from cloud secret manager at boot; never bake into images
- Local dev: `.env` file gitignored

## Disaster recovery

- Managed Postgres backups + tested restore runbook
- Infra-as-code (Terraform / Pulumi) — recreate env in <1 hour
- Document RTO/RPO targets and verify them
