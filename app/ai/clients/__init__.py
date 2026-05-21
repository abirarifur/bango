"""LLMClient protocol and provider implementations (OpenAIClient day-one).

Keep call sites importing from here, NOT from `openai` directly, so swapping
providers later (e.g. vLLM) is a one-class change.
"""
