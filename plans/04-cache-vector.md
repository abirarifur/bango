# Cache & Vector Search

## Cache / session store / rate-limit backend

**Decision: Redis 7+.** Industry standard, mature ops, every client library supports it, single store for cache + rate-limit counters + queue backend. No further comparison needed for day-one — this is settled.

Wire-compatible alternatives to keep in mind only if Redis hits a real ceiling later:

- **Valkey** — OSS fork of Redis (post-license change), drop-in compatible. Swap-in if Redis licensing becomes a concern.
- **DragonflyDB** — multi-threaded, higher throughput per node. Consider if we outgrow a single Redis instance and don't want to shard yet.

### Usage patterns

- **HTTP response cache** for idempotent GETs (short TTL, key on full request)
- **Rate-limit counters** (token bucket / sliding window)
- **Session / refresh token store** (if not using stateless JWTs only)
- **LLM response cache** — exact match by prompt hash for cheap wins
- **Hot data cache** in front of Postgres (cache-aside pattern)

### Client

- `redis-py` async (`redis.asyncio`) — official, well-maintained
- Wrap in a thin service layer; avoid scattering raw Redis calls through the code

## Vector search

| Option | When to pick |
|---|---|
| **pgvector** (start here) | Already running Postgres — one fewer system. Good up to ~10M vectors with reasonable filters. |
| **Qdrant** | Outgrew pgvector, need advanced filtering, want a dedicated vector DB with a clean API |
| **Weaviate** | Want hybrid (keyword + vector) search built-in, GraphQL API |
| **Pinecone** | Want fully managed and don't mind vendor lock-in |

### Recommendation

Start with **pgvector**. Migrate to Qdrant only if you hit a real ceiling — by then you'll know your access patterns and the migration is well-trodden.

Index types in pgvector: `ivfflat` for moderate datasets, `hnsw` for higher recall (slower build, faster query). Always create the index **after** bulk loading initial data.

## Semantic LLM cache (optional, high-value)

For expensive LLM calls with repeated semantic intent:
- Embed the prompt
- Look up nearest neighbor in a small vector cache (Redis with `redis-vector` or pgvector)
- If similarity > threshold, return cached response
- Libraries: `GPTCache`, or roll your own (often simpler)

Watch out: semantic caching can return stale or wrong-for-context answers. Use only where prompts are genuinely repetitive (e.g. FAQ-like flows).

## Cache invalidation rules

- Cache only what's expensive to compute or fetch
- Always set a TTL — no infinite caches
- Use cache keys that include tenant ID and a schema version (`v1:tenant:42:user:5`)
- Have a "flush by prefix" capability for incident response
