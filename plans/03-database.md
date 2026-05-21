# Database

## Options

| Option | When to pick |
|---|---|
| **PostgreSQL 16+** (recommended) | Default. JSONB for flexible AI metadata, `pgvector` for embeddings = one DB for relational + vector work. Mature ops story. |
| **MongoDB** | Only if your data is deeply document-shaped and schemaless from day one — rare for a B2B API |
| **CockroachDB / Aurora** | If you need multi-region writes from day one; otherwise unnecessary complexity |

## Recommendation: **PostgreSQL 16+**

One database covers relational data, JSONB document storage, and vector search (via `pgvector`). Fewer moving parts means fewer failure modes and one set of backups.

## Driver & ORM

- **Driver:** `asyncpg` (fastest async Postgres driver)
- **ORM:** SQLAlchemy 2.0 async — mature, typed, supports raw SQL escape hatches
  - Alternatives: Piccolo (lighter), Tortoise (Django-like) — pick if team prefers
- **Migrations:** Alembic (autogenerate + manual review of every migration)

## Schema hygiene from day one

- `id UUID PRIMARY KEY DEFAULT gen_random_uuid()` — not bigint serials (leaks counts, ugly in B2B URLs)
- `created_at`, `updated_at` `timestamptz` on every table
- Soft delete via `deleted_at` only where business needs it; otherwise hard delete
- Multi-tenant: `tenant_id` column on every tenant-scoped table + composite indexes
- Row-level security (RLS) policies if you ever co-locate tenant data — set this up early, not after a leak

## Connection pooling

- **PgBouncer** (transaction pooling) in front of Postgres
- App-level pool: SQLAlchemy `pool_size` tuned per worker count
- For Cloud Run / serverless: use a pooled connection string (Supabase pooler, RDS Proxy, etc.)

## Backups & DR

- Managed Postgres (RDS, Cloud SQL, Supabase) — let the provider handle PITR
- Test restores quarterly (an untested backup is not a backup)

## What NOT to do

- Don't put vector embeddings in a separate DB until pgvector hits a real limit (~10M vectors with filters)
- Don't use the ORM for analytics queries — raw SQL + read replica
- Don't share one DB across services as the system grows — plan service boundaries early
