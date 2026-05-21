# Self-Hosted & Fine-Tuned Models — FUTURE / DEFERRED

> **Status: not day-one work.** This file is reference material for when we decide to serve our own models or fine-tune open weights. Nothing here gets built until a real trigger lands (see "When to switch" below). Day-one work lives in [06-ai-tooling.md](06-ai-tooling.md).

## When to switch off hosted APIs

Build this layer only when **one of these is concrete and measured**, not anticipated:

- **Cost**: spend on hosted inference exceeds the all-in cost of running our own GPUs
- **Latency**: we need <100ms TTFT and hosted APIs can't deliver
- **Data sovereignty / compliance**: a customer requires data never leaves our infra
- **Capability gap**: an open model fine-tuned on our data outperforms hosted on the task
- **Vendor risk**: rate limits, ToS changes, or outages disrupt the business

Don't switch for ideology — switch when one of the above is concrete.

## The one thing we DO build day-one

The thin `LLMClient` interface (see [06-ai-tooling.md](06-ai-tooling.md) — "Provider abstraction layer"). It costs nothing now and means swapping in a `VLLMClient` later is a single new class, not a codebase rewrite.

---

## Self-hosted model serving

### Serving stack options

| Option | Strengths | Trade-off |
|---|---|---|
| **vLLM** (recommended for LLMs) | Highest throughput via paged attention + continuous batching, OpenAI-compatible API, simple deploy | LLM-only; not for diffusion / vision |
| **TGI** (Text Generation Inference, HF) | HF-native, good ecosystem fit | Slower than vLLM on most benchmarks |
| **SGLang** | Fast (RadixAttention), great for structured generation / agents | Younger, smaller community than vLLM |
| **Triton Inference Server** | Multi-framework (PyTorch, TF, ONNX, TensorRT), production-grade | Heavier ops, steeper learning curve — pick if mixing modalities |
| **Ray Serve / BentoML** | Python-native, flexible pipelines, batching | More glue code; less optimized than vLLM out of the box |
| **Modal / Replicate / RunPod** | Managed serverless GPU, scale-to-zero | Pay per second; vendor dependency |

**Pick:** vLLM for LLM inference. Triton or Ray Serve only if we serve mixed-modality models. Modal/Replicate for prototypes before owning GPUs.

### Open-weight models to consider

- **Llama 3.x family** — strong general-purpose, permissive license for most use cases
- **Qwen 2.5** — strong reasoning, multilingual
- **Mistral / Mixtral** — efficient, good license
- **DeepSeek** — strong code + reasoning
- **Phi family** — small, on-device viable

Track licenses carefully — some "open" models have commercial restrictions.

### GPU infrastructure

- **Inference**: A10G / L4 for 7-13B models, A100/H100 for 70B+; quantize aggressively (AWQ, GPTQ, FP8) to fit
- **Cold start**: keep min replicas warm for latency-sensitive paths; use scale-to-zero only for batch
- **Cloud GPU**: AWS g6/p5, GCP A100/H100, RunPod, Lambda Labs (cheap), CoreWeave
- **Networking**: model weights are big — colocate weight storage (S3/GCS) with serving region

When this lands, deployment likely shifts from Cloud Run/Fargate to **Kubernetes** (EKS/GKE) — see [08-deployment.md](08-deployment.md).

---

## Fine-tuning

Almost always preferred over training-from-scratch. Goal: take a strong open base model and adapt it to our domain.

### Approach (recommended order)

1. **Prompting + few-shot first** — solves more than people expect
2. **RAG** — when the gap is knowledge, not behavior
3. **LoRA / QLoRA fine-tune** — when we need consistent behavior, format, or domain voice
4. **Full fine-tune** — only when LoRA isn't enough (rare)
5. **DPO / ORPO** — preference alignment on top of SFT
6. **Pretraining** — almost never. Reserve for "we have a unique dataset and a budget of millions."

### Stack

| Layer | Tool |
|---|---|
| **Base library** | `transformers` + `peft` (Hugging Face) |
| **Trainer** | `trl` for SFT/DPO; **Axolotl** for declarative configs; **Unsloth** for fast LoRA on a single GPU |
| **Data versioning** | Hugging Face Datasets + DVC, or LakeFS |
| **Experiment tracking** | **Weights & Biases** (recommended) or **MLflow** (self-host) |
| **Distributed training** | DeepSpeed / FSDP for multi-GPU; Accelerate as the launcher |
| **Hyperparam search** | Optuna or Ray Tune |
| **Model registry** | HF Hub private repo, or MLflow Model Registry |

### Data pipeline

- Treat training data as a versioned asset (DVC / LakeFS) — every model run pinned to a dataset hash
- Synthetic data generation: use the hosted models we're trying to replace as teachers (distillation)
- Quality > quantity for fine-tunes — 1k clean examples beats 100k noisy ones
- PII scrubbing + license review on every dataset
- Held-out eval set frozen at project start — don't tune against it

### Evaluation for trained models

- **`lm-evaluation-harness`** for standard benchmarks (MMLU, GSM8K, HumanEval) as sanity checks
- **Domain eval set** — the only one that actually matters — built from real customer queries
- **A/B vs the current model** in a shadow-traffic mode before promoting
- **LLM-as-judge** with a strong hosted model rating outputs against rubrics
- Block promotion on regressions

### Operational pattern

- Treat each fine-tune as an immutable artifact: `model_id = base + dataset_hash + config_hash + training_run_id`
- Model registry stores the artifact; serving config references it by ID
- Roll out with canary traffic; keep the previous model warm for instant rollback
- Log inputs + outputs (with consent + retention policy) for the next training cycle

### What to defer even within this phase

- **Pretraining from scratch** — unless we have a clear, funded, multi-quarter program
- **RLHF with our own reward model** — DPO/ORPO get most of the benefit at a fraction of the complexity
- **Custom architectures** — start from open weights and adapt

---

## Logging data for the future fine-tune

The one thing worth doing **now** to enable this later: when we serve hosted-provider responses, capture (with appropriate consent + retention) the **input → output** pairs from production. By the time we want to fine-tune, we'll have a real dataset of in-domain examples — which is the hardest part to manufacture later.

Wire this into the audit/observability layer ([07-observability.md](07-observability.md) and Langfuse) so it doesn't need a separate pipeline.
