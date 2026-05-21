# Security & Auth

> **Architecture note:** Authentication is owned by a **separate central auth service**. A user who logs in to any service in the platform receives credentials that grant access to every service (SSO). This service is a **token validator/consumer** — it does not store passwords, run login flows, or issue user tokens. See "Token validation pattern" below.

## AuthN — token validation (delegated to central auth)

### Token format

Assume the central auth service issues **JWTs** with these properties:

- **Algorithm:** RS256 or ES256 (asymmetric). This service must never need the signing key — only the public key.
- **Claims (expected):**
  - `iss` — identifies the central auth service (must match expected value)
  - `aud` — list of audiences; this service's identifier must be present
  - `sub` — user ID (stable, opaque)
  - `tenant_id` — tenant/org ID
  - `scopes` or `permissions` — what the token is allowed to do
  - `iat`, `exp` — short-lived access tokens (recommended: 5–15 min)
  - `jti` — unique token ID (needed if we ever support revocation)
- **Refresh tokens** are held by the client and exchanged with the central auth service. **This service never sees refresh tokens.**

### Validation pattern: JWKS (recommended)

| Option | Trade-off |
|---|---|
| **JWKS** (recommended) — fetch public keys from `<auth-service>/.well-known/jwks.json`, cache, validate locally | Fast (no per-request network call), works at scale, key rotation handled by JWKS `kid` |
| **Introspection** — call `<auth-service>/introspect` on every request | Centralized revocation, but adds a network hop per request and a hard dependency on auth being up |
| **Hybrid** — JWKS validation + cached introspection for revocation checks | Best of both, more complexity |

**Pick:** JWKS for the access path. Use introspection only on the auth callback / refresh path if needed.

Implementation:
- Library: `python-jose[cryptography]` or `PyJWT[crypto]` for JWT validation
- Cache JWKS in memory with TTL (e.g. 1 hour) + refresh on `kid` miss
- Reject tokens with: wrong `iss`, missing `aud` match, expired, bad signature
- FastAPI dependency that returns a typed `Principal` (user_id, tenant_id, scopes) — used by every protected route

### Revocation

Short access-token lifetime is the primary revocation mechanism. If we need immediate revocation:
- Central auth publishes a **revocation list** (jti) to Redis (pub/sub or short TTL keys)
- This service checks Redis on validation; if jti is in the deny-list, reject
- Cost: one Redis GET per request (cheap)

## Machine-to-machine auth (B2B partners)

Two options — pick based on whether the central auth service handles M2M too:

| Option | When |
|---|---|
| **Central auth issues service tokens** (OAuth2 client-credentials flow) | Preferred — keeps all auth in one place. Partners get a `client_id` + `client_secret` from central auth, exchange for short-lived JWTs. |
| **This service issues API keys directly** | Only if central auth doesn't yet support M2M. Standard API-key model (hashed, prefixed, rotatable). |

Recommendation: **push M2M into the central auth service** if it's already designed for it. One auth surface to secure and audit.

## AuthZ (authorization)

The token tells us *who* the user is. This service decides *what they can do*.

- **Scopes** come from the token (`token.scopes`) — coarse-grained capability checks (`completions:write`, `embeddings:read`)
- **Roles / permissions** come from the token OR from a local cache synced from central auth
- **Resource-level checks** (this user can access this specific document) happen in this service — central auth doesn't know about our domain objects

Pattern: a `require_scope("...")` FastAPI dependency for endpoint-level checks; explicit `check_can_access(principal, resource)` calls inside handlers for resource-level checks.

## Rate limiting

- **Library:** `slowapi` (FastAPI-native) backed by Redis
- **Keyed on:** `principal.user_id` (for human users) and `principal.client_id` (for service tokens) — not IP, since SSO means many users may share egress IPs
- **Per-endpoint + per-tenant limits** (B2B tenants get quota by contract)
- **Edge enforcement** at API gateway as a second layer

## Secrets management

- **AWS Secrets Manager / GCP Secret Manager** for provider keys (Anthropic, OpenAI), DB credentials
- **JWKS URL** is the only "auth secret" this service needs — it's public anyway
- Local dev: `.env` (gitignored) + `pydantic-settings`
- Rotate provider API keys on a schedule

## Transport & headers

- TLS 1.3 terminated at the LB
- HSTS, `X-Content-Type-Options: nosniff`, strict `Content-Security-Policy` where applicable
- CORS allow-list (no `*` in production)
- **Trust auth-service certificates** — if you fetch JWKS over HTTPS, validate the cert chain (don't disable verify)

## Input/output safety

- Pydantic models on every request body — reject unknown fields by default
- Explicit response models (do **not** return ORM objects directly)
- Size limits on request bodies (especially uploads, embeddings batches)
- SQL: parameterized queries only (use SQLAlchemy / asyncpg parameters, never f-strings)

## LLM-specific security

- **Prompt injection defense:** treat all model output as untrusted user input — never `eval`, never execute as SQL/code without separate sandboxing
- **Token budget caps per tenant/principal** — enforced before the LLM call, not after
- **PII scrubbing** before sending to third-party providers if regulated data
- **Content filtering** on outputs flowing to other systems
- **Audit log** of every prompt/response with `user_id`, `tenant_id`, `request_id` for forensics

## Audit & forensics

- Log every authentication decision (allow/deny) with principal + reason
- Log every mutating operation with `principal.user_id`, `tenant_id`, `request_id`, `route`, `outcome`
- Stream audit logs to a separate sink (not the same bucket as app logs) for tamper resistance
- Retain per compliance needs (typically 90 days hot, 1+ year cold)

## Operational dependency on central auth

Because auth is delegated, plan for the failure modes:

- **Central auth down:** JWKS cache means existing tokens still validate; new logins are blocked. Document the user-visible behavior.
- **JWKS key rotation:** must work without restart — refresh on unknown `kid`
- **Clock skew:** allow ~30s leeway on `exp` / `iat`
- **Service identity:** how does *this* service authenticate to central auth (for introspection, key fetch, etc.)? mTLS or a service credential — agree this with the auth team.

## Other hygiene

- Dependency scanning: `pip-audit` or `safety` in CI
- Secret scanning: `gitleaks` pre-commit + GitHub secret scanning
- OWASP API Top 10 review before launch
- Request ID propagation through every log line and downstream call (including to central auth)
