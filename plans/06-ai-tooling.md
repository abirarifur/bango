# AI / LLM Tooling

> **Scope:** Day-one work uses hosted providers (Anthropic, OpenAI). Self-hosted serving and fine-tuning live in [11-self-hosted-models.md](11-self-hosted-models.md) and are explicitly deferred until a real trigger lands.

## Provider SDK — OpenAI (single SDK, day-one)

**Decision:** the project uses the **OpenAI SDK** (`openai`) only for day-one. One SDK keeps the dependency surface small and gives us chat + embeddings + moderation under one client when we need them.

- **Chat / completions:** OpenAI chat models via `openai.AsyncOpenAI`
- **Streaming:** use the SDK's native streaming for SSE responses to clients
- **Embeddings:** deferred — not day-one. When we add RAG, we'll use OpenAI's embedding models so we stay on one SDK.
- **Moderation:** available on the same SDK if/when we need content filtering on outputs

## Provider abstraction layer (still worth doing)

Even though we're on one SDK day-one, keep a thin internal `LLMClient` interface so call sites don't import `openai` directly. This means swapping providers later (or adding a self-hosted vLLM endpoint with an OpenAI-compatible API — see [11-self-hosted-models.md](11-self-hosted-models.md)) is a one-class change, not a codebase rewrite.

```python
class LLMClient(Protocol):
    async def complete(self, *, messages, model, **kwargs) -> Completion: ...
    async def stream(self, *, messages, model, **kwargs) -> AsyncIterator[Chunk]: ...
    # embed(...) added when RAG lands
```

Day-one implementation: `OpenAIClient` wrapping `openai.AsyncOpenAI`.

## Orchestration / agent frameworks

| Option | When to use |
|---|---|
| **Direct SDK calls + your own code** | Simple chat, single-shot generation, basic RAG. The honest default. |
| **`pydantic-ai`** | Typed structured-output workflows, light agent loops, FastAPI-shaped DX |
| **LangGraph** | Multi-step agents with explicit state machines; good for complex flows |
| **LangChain** | Avoid unless you specifically need an obscure integration — heavy, leaky abstractions |

Recommendation: start with direct SDK calls. Add `pydantic-ai` when you need structured outputs across many call sites. Add LangGraph only when you have genuine multi-step agentic flows.

## Prompt management

- Store prompts in versioned Python modules (or YAML) — not strings scattered through handlers
- Each prompt has: an ID, a version, a description, and tests
- OpenAI's automatic **prompt caching** kicks in on repeated prefixes (1024+ tokens) — structure system prompts so the stable portion is at the top to maximize cache hits

## Observability for LLM calls

| Tool | Strengths |
|---|---|
| **Langfuse** (recommended) | Self-hostable, traces prompts/responses/tokens/cost, supports evals |
| **Arize Phoenix** | Strong eval workflow, good for offline analysis |
| **Helicone** | Proxy-based; easy to drop in but adds a network hop |

Track per call: tenant ID, user ID, prompt ID + version, model, input tokens, output tokens, latency, cost, cache hit/miss, error.

## Evaluation

- **`promptfoo`** or **`deepeval`** in CI — regression tests for prompt changes
- Golden set of representative inputs with expected output shapes (not exact match — use LLM-as-judge or rubric)
- Run evals on every prompt change before deploy

## Cost controls

- Per-tenant token budget caps (enforced before the call, not after)
- Daily spend alerts (OpenAI dashboard + your own metric)
- Cache aggressively — both exact and semantic where appropriate
- Choose the cheapest OpenAI model that meets the quality bar; benchmark per use case before committing

## Vector / RAG specifics

- Embedding model: pick one and stick with it (re-embedding everything is expensive)
- Chunking strategy: store metadata (source, page, position) alongside the vector
- Re-ranking: a small cross-encoder pass over top-K vector hits dramatically improves quality
- Hybrid search (BM25 + vector) beats pure vector on most B2B use cases — pgvector + Postgres full-text or Weaviate

## Capturing data for future fine-tuning

If self-hosted/fine-tuned models are even a possibility down the road, the cheapest investment now is **logging real input→output pairs** through the audit + Langfuse pipeline. By the time you want to fine-tune, you'll have an in-domain dataset that would otherwise be impossible to manufacture. See [11-self-hosted-models.md](11-self-hosted-models.md).
