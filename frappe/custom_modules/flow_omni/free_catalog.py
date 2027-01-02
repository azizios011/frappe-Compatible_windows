"""Curated free-tier provider & model catalog ported from OmniRoute reference data.

Zero runtime dependency on OmniRoute: this snapshot is self-contained inside flow_omni.
"""

from __future__ import annotations

# Routing strategies inspired by OmniRoute src/shared/constants/routingStrategies.ts
ROUTING_STRATEGIES = [
    {"value": "priority", "label": "Priority", "description": "Try targets in exact order, falling back on error/429."},
    {"value": "round-robin", "label": "Round Robin", "description": "Rotate evenly across healthy targets."},
    {"value": "weighted", "label": "Weighted", "description": "Distribute requests proportionally to target weights."},
    {"value": "least-used", "label": "Least Used", "description": "Pick the healthy target with fewest requests today."},
    {"value": "cost-optimized", "label": "Cost Optimized", "description": "Prefer free-tier and lowest-cost healthy targets first."},
    {"value": "fill-first", "label": "Fill First", "description": "Exhaust the first healthy target quota before moving to the next."},
    {"value": "random", "label": "Random", "description": "Choose randomly among healthy targets."},
]

# Default OpenAI-compatible provider presets (free-tier friendly, zero Node daemon needed)
PROVIDER_PRESETS = [
    {
        "provider_key": "openrouter",
        "display_name": "OpenRouter",
        "base_url": "https://openrouter.ai/api/v1",
        "api_format": "chat_completions",
        "is_free_tier": 1,
        "auth_type": "api_key",
        "signup_url": "https://openrouter.ai/keys",
        "free_note": "10+ permanent :free models (50 req/day free, 1000/day after $10 credit).",
    },
    {
        "provider_key": "groq",
        "display_name": "Groq",
        "base_url": "https://api.groq.com/openai/v1",
        "api_format": "chat_completions",
        "is_free_tier": 1,
        "auth_type": "api_key",
        "signup_url": "https://console.groq.com/keys",
        "free_note": "Ultra-fast free tier with generous daily RPM/TPD limits.",
    },
    {
        "provider_key": "gemini",
        "display_name": "Google Gemini (OpenAI API)",
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai",
        "api_format": "chat_completions",
        "is_free_tier": 1,
        "auth_type": "api_key",
        "signup_url": "https://aistudio.google.com/apikey",
        "free_note": "Free Gemini Flash / Flash-Lite tiers via Google AI Studio key.",
    },
    {
        "provider_key": "cerebras",
        "display_name": "Cerebras",
        "base_url": "https://api.cerebras.ai/v1",
        "api_format": "chat_completions",
        "is_free_tier": 1,
        "auth_type": "api_key",
        "signup_url": "https://cloud.cerebras.ai/",
        "free_note": "High-speed free tier inference on Llama & Qwen models.",
    },
    {
        "provider_key": "mistral",
        "display_name": "Mistral AI",
        "base_url": "https://api.mistral.ai/v1",
        "api_format": "chat_completions",
        "is_free_tier": 1,
        "auth_type": "api_key",
        "signup_url": "https://console.mistral.ai/api-keys/",
        "free_note": "Free Experiment plan with rate-limited access to Mistral models.",
    },
    {
        "provider_key": "nvidia",
        "display_name": "NVIDIA NIM",
        "base_url": "https://integrate.api.nvidia.com/v1",
        "api_format": "chat_completions",
        "is_free_tier": 1,
        "auth_type": "api_key",
        "signup_url": "https://build.nvidia.com/",
        "free_note": "Free developer credits & rate-limited open-weight models.",
    },
    {
        "provider_key": "cohere",
        "display_name": "Cohere",
        "base_url": "https://api.cohere.ai/compatibility/v1",
        "api_format": "chat_completions",
        "is_free_tier": 1,
        "auth_type": "api_key",
        "signup_url": "https://dashboard.cohere.com/api-keys",
        "free_note": "Free trial API key for Command models (OpenAI-compatible).",
    },
    {
        "provider_key": "sambanova",
        "display_name": "SambaNova Cloud",
        "base_url": "https://api.sambanova.ai/v1",
        "api_format": "chat_completions",
        "is_free_tier": 1,
        "auth_type": "api_key",
        "signup_url": "https://cloud.sambanova.ai/apis",
        "free_note": "Free tier with fast Llama/DeepSeek/Qwen models.",
    },
    {
        "provider_key": "huggingface",
        "display_name": "Hugging Face Router",
        "base_url": "https://router.huggingface.co/v1",
        "api_format": "chat_completions",
        "is_free_tier": 1,
        "auth_type": "api_key",
        "signup_url": "https://huggingface.co/settings/tokens",
        "free_note": "Free monthly inference credits across open models.",
    },
    {
        "provider_key": "ollama",
        "display_name": "Ollama (Local)",
        "base_url": "http://127.0.0.1:11434/v1",
        "api_format": "chat_completions",
        "is_free_tier": 1,
        "auth_type": "none",
        "signup_url": "https://ollama.com/download",
        "free_note": "100% free local models, no API key required.",
    },
    {
        "provider_key": "lmstudio",
        "display_name": "LM Studio (Local)",
        "base_url": "http://127.0.0.1:1234/v1",
        "api_format": "chat_completions",
        "is_free_tier": 1,
        "auth_type": "none",
        "signup_url": "https://lmstudio.ai/",
        "free_note": "100% free local OpenAI-compatible server.",
    },
    {
        "provider_key": "cloudflare-ai",
        "display_name": "Cloudflare Workers AI",
        "base_url": "https://api.cloudflare.com/client/v4/accounts/YOUR_ACCOUNT_ID/ai/v1",
        "api_format": "chat_completions",
        "is_free_tier": 1,
        "auth_type": "api_key",
        "signup_url": "https://dash.cloudflare.com/",
        "free_note": "10,000 free Neurons/day across Llama, Qwen, Mistral & more.",
    },
    {
        "provider_key": "openai",
        "display_name": "OpenAI",
        "base_url": "https://api.openai.com/v1",
        "api_format": "chat_completions",
        "is_free_tier": 0,
        "auth_type": "api_key",
        "signup_url": "https://platform.openai.com/api-keys",
        "free_note": "Paid API; can be used as fallback or premium route.",
    },
    {
        "provider_key": "deepseek",
        "display_name": "DeepSeek",
        "base_url": "https://api.deepseek.com/v1",
        "api_format": "chat_completions",
        "is_free_tier": 0,
        "auth_type": "api_key",
        "signup_url": "https://platform.deepseek.com/api_keys",
        "free_note": "Low-cost OpenAI-compatible API.",
    },
    {
        "provider_key": "xai",
        "display_name": "xAI (Grok)",
        "base_url": "https://api.x.ai/v1",
        "api_format": "chat_completions",
        "is_free_tier": 0,
        "auth_type": "api_key",
        "signup_url": "https://console.x.ai/",
        "free_note": "OpenAI-compatible Grok models.",
    },
]

# Rough paid-equivalent USD per 1M tokens for free-savings estimation
DEFAULT_PAID_EQUIV_PER_1M_INPUT = 0.50
DEFAULT_PAID_EQUIV_PER_1M_OUTPUT = 1.50

FREE_MODEL_CATALOG = [
    {
        "provider": "agentrouter",
        "model_id": "gpt-5.6-sol",
        "display_name": "GPT-5.6 Sol",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "agy",
        "model_id": "gemini-4-hydrogen-xhigh",
        "display_name": "Gemini 4 Hydrogen (XHigh)",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "avoid"
    },
    {
        "provider": "agy",
        "model_id": "gemini-4-hydrogen-high",
        "display_name": "Gemini 4 Hydrogen (High)",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "avoid"
    },
    {
        "provider": "agy",
        "model_id": "gemini-4-hydrogen-medium",
        "display_name": "Gemini 4 Hydrogen (Medium)",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "avoid"
    },
    {
        "provider": "agy",
        "model_id": "gemini-4-hydrogen-low",
        "display_name": "Gemini 4 Hydrogen (Low)",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "avoid"
    },
    {
        "provider": "ai21",
        "model_id": "jamba-large-1.7",
        "display_name": "jamba-large-1.7",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "avoid"
    },
    {
        "provider": "ai21",
        "model_id": "jamba-mini-2",
        "display_name": "jamba-mini-2",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "avoid"
    },
    {
        "provider": "bazaarlink",
        "model_id": "auto:free",
        "display_name": "Auto Free (Zero Cost)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1440000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "byteplus",
        "model_id": "dola-seed-2-1-turbo-260628",
        "display_name": "Dola Seed 2.1 Turbo",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 500000,
        "tos": "caution"
    },
    {
        "provider": "byteplus",
        "model_id": "seed-2-0-lite-260428",
        "display_name": "Seed 2.0 Lite",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 500000,
        "tos": "caution"
    },
    {
        "provider": "byteplus",
        "model_id": "seed-2-0-mini-260428",
        "display_name": "Seed 2.0 Mini",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 500000,
        "tos": "caution"
    },
    {
        "provider": "byteplus",
        "model_id": "seed-2-0-code-preview-260328",
        "display_name": "Seed 2.0 Code Preview",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 500000,
        "tos": "caution"
    },
    {
        "provider": "byteplus",
        "model_id": "seed-2-0-pro-260328",
        "display_name": "Seed 2.0 Pro",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 500000,
        "tos": "caution"
    },
    {
        "provider": "byteplus",
        "model_id": "deepseek-v4-1-flash-economy-261017",
        "display_name": "DeepSeek V4.1 Flash Economy",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 500000,
        "tos": "caution"
    },
    {
        "provider": "byteplus",
        "model_id": "deepseek-v4-1-flash-261017",
        "display_name": "DeepSeek V4.1 Flash",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 500000,
        "tos": "caution"
    },
    {
        "provider": "byteplus",
        "model_id": "deepseek-v4-1-flash-260910",
        "display_name": "DeepSeek V4.1 Flash (260910)",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 500000,
        "tos": "caution"
    },
    {
        "provider": "byteplus",
        "model_id": "deepseek-v4-pro-ga-260813",
        "display_name": "DeepSeek V4 Pro GA",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 500000,
        "tos": "caution"
    },
    {
        "provider": "byteplus",
        "model_id": "deepseek-v4-flash-ga-260731",
        "display_name": "DeepSeek V4 Flash GA",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 500000,
        "tos": "caution"
    },
    {
        "provider": "byteplus",
        "model_id": "deepseek-v4-flash-260425",
        "display_name": "DeepSeek V4 Flash",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 500000,
        "tos": "caution"
    },
    {
        "provider": "byteplus",
        "model_id": "deepseek-v4-pro-260425",
        "display_name": "DeepSeek V4 Pro",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 500000,
        "tos": "caution"
    },
    {
        "provider": "byteplus",
        "model_id": "glm-5-3-flash-260828",
        "display_name": "GLM 5.3 Flash",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 500000,
        "tos": "caution"
    },
    {
        "provider": "byteplus",
        "model_id": "glm-5-2-260617",
        "display_name": "GLM 5.2",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 500000,
        "tos": "caution"
    },
    {
        "provider": "bytez",
        "model_id": "mistralai/Mistral-7B-Instruct-v0.3",
        "display_name": "mistralai/Mistral-7B-Instruct-v0.3",
        "free_type": "recurring-credit",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "ambiguous"
    },
    {
        "provider": "cerebras",
        "model_id": "gpt-oss-120b",
        "display_name": "GPT OSS 120B",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "cloudflare-ai",
        "model_id": "@cf/mistral/mistral-7b-instruct-v0.2-lora",
        "display_name": "Mistral 7B (🆓)",
        "free_type": "recurring-daily",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "cloudflare-ai",
        "model_id": "@cf/qwen/qwen2.5-coder-32b-instruct",
        "display_name": "Qwen 2.5 Coder 32B (🆓)",
        "free_type": "recurring-daily",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "cloudflare-ai",
        "model_id": "@cf/meta/llama-3.3-70b-instruct-fp8-fast",
        "display_name": "Llama 3.3 70B (FP8 Fast 🆓 ~150 resp/day)",
        "free_type": "recurring-daily",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "cloudflare-ai",
        "model_id": "@cf/zai-org/glm-4.7-flash",
        "display_name": "GLM 4.7 Flash (🆓)",
        "free_type": "recurring-daily",
        "monthly_tokens": 22700000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "cloudflare-ai",
        "model_id": "@cf/google/gemma-4-26b-a4b-it",
        "display_name": "Gemma 4 26B (🆓)",
        "free_type": "recurring-daily",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "cloudflare-ai",
        "model_id": "@cf/mistralai/mistral-small-3.1-24b-instruct",
        "display_name": "Mistral Small 3.1 24B (🆓)",
        "free_type": "recurring-daily",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "cohere",
        "model_id": "command-a-reasoning-08-2025",
        "display_name": "Command A Reasoning (Aug 2025)",
        "free_type": "recurring-monthly",
        "monthly_tokens": 800000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "cohere",
        "model_id": "command-a-vision-07-2025",
        "display_name": "Command A Vision (Jul 2025)",
        "free_type": "recurring-monthly",
        "monthly_tokens": 800000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "cohere",
        "model_id": "command-a-03-2025",
        "display_name": "Command A (Mar 2025)",
        "free_type": "recurring-monthly",
        "monthly_tokens": 800000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "cohere",
        "model_id": "command-r7b-12-2024",
        "display_name": "Command R7B (Dec 2024)",
        "free_type": "recurring-monthly",
        "monthly_tokens": 800000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "cohere",
        "model_id": "command-r-plus-08-2024",
        "display_name": "Command R Plus (Aug 2024)",
        "free_type": "recurring-monthly",
        "monthly_tokens": 800000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "cohere",
        "model_id": "command-r-08-2024",
        "display_name": "Command R (Aug 2024)",
        "free_type": "recurring-monthly",
        "monthly_tokens": 800000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "doubao",
        "model_id": "doubao-seed-2-1-pro-260915",
        "display_name": "Doubao Seed 2.1 Pro",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "ambiguous"
    },
    {
        "provider": "doubao",
        "model_id": "doubao-seed-2-1-lite-260915",
        "display_name": "Doubao Seed 2.1 Lite",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "ambiguous"
    },
    {
        "provider": "doubao",
        "model_id": "doubao-seed-2-1-turbo-260628",
        "display_name": "Doubao Seed 2.1 Turbo",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "ambiguous"
    },
    {
        "provider": "duckduckgo-web",
        "model_id": "gpt-5.4-mini",
        "display_name": "GPT-5.4 Mini",
        "free_type": "keyless",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "avoid"
    },
    {
        "provider": "duckduckgo-web",
        "model_id": "gpt-5.6-luna",
        "display_name": "GPT-5.6 Luna",
        "free_type": "keyless",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "avoid"
    },
    {
        "provider": "duckduckgo-web",
        "model_id": "claude-haiku-4-5",
        "display_name": "Claude Haiku 4.5",
        "free_type": "keyless",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "avoid"
    },
    {
        "provider": "duckduckgo-web",
        "model_id": "mistral-small-2603",
        "display_name": "Mistral Small 4",
        "free_type": "keyless",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "avoid"
    },
    {
        "provider": "duckduckgo-web",
        "model_id": "tinfoil/gpt-oss-120b",
        "display_name": "gpt-oss 120B",
        "free_type": "keyless",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "avoid"
    },
    {
        "provider": "duckduckgo-web",
        "model_id": "tinfoil/gemma4-31b",
        "display_name": "Gemma 4 31B",
        "free_type": "keyless",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "avoid"
    },
    {
        "provider": "freemodel-dev",
        "model_id": "gpt-5.5",
        "display_name": "GPT-5.5",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "unknown"
    },
    {
        "provider": "freemodel-dev",
        "model_id": "gpt-5.4",
        "display_name": "GPT-5.4",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "unknown"
    },
    {
        "provider": "freemodel-dev",
        "model_id": "gpt-5.4-mini",
        "display_name": "GPT-5.4 Mini",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "unknown"
    },
    {
        "provider": "freemodel-dev",
        "model_id": "gpt-5.3-codex",
        "display_name": "GPT-5.3 Codex",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "unknown"
    },
    {
        "provider": "gemini",
        "model_id": "gemini-2.5-flash",
        "display_name": "Gemini 2.5 Flash",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "gemini",
        "model_id": "gemini-2.5-flash-lite",
        "display_name": "Gemini 2.5 Flash-Lite",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "gemini",
        "model_id": "gemini-3-flash-preview",
        "display_name": "Gemini 3 Flash Preview",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "gemini",
        "model_id": "gemini-3.1-flash-lite",
        "display_name": "Gemini 3.1 Flash-Lite",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "gemini",
        "model_id": "gemini-3.5-flash-lite",
        "display_name": "Gemini 3.5 Flash-Lite",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "gemini",
        "model_id": "gemini-3.6-flash",
        "display_name": "Gemini 3.6 Flash",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "gemini",
        "model_id": "gemini-3.8-flash",
        "display_name": "Gemini 3.8 Flash",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "groq",
        "model_id": "openai/gpt-oss-120b",
        "display_name": "GPT-OSS 120B",
        "free_type": "recurring-daily",
        "monthly_tokens": 6000000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "groq",
        "model_id": "openai/gpt-oss-20b",
        "display_name": "GPT-OSS 20B",
        "free_type": "recurring-daily",
        "monthly_tokens": 6000000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "groq",
        "model_id": "openai/gpt-oss-safeguard-20b",
        "display_name": "GPT-OSS Safeguard 20B",
        "free_type": "recurring-daily",
        "monthly_tokens": 6000000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "groq",
        "model_id": "qwen/qwen3.8-27b",
        "display_name": "Qwen3.8 27B",
        "free_type": "recurring-daily",
        "monthly_tokens": 6000000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "iflytek",
        "model_id": "lite",
        "display_name": "Spark Lite",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "avoid"
    },
    {
        "provider": "kilo-gateway",
        "model_id": "kilo-auto/free",
        "display_name": "Kilo Auto Free (auto-router)",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "kilo-gateway",
        "model_id": "openrouter/free",
        "display_name": "OpenRouter Free Models Router",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "kilo-gateway",
        "model_id": "nvidia/nemotron-3-ultra-550b-a55b:free",
        "display_name": "NVIDIA Nemotron 3 Ultra (free)",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "kilo-gateway",
        "model_id": "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free",
        "display_name": "NVIDIA Nemotron 3 Nano Omni (free)",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "kilocode",
        "model_id": "kilo-auto/free",
        "display_name": "Kilo Auto Free (auto-router)",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "kilocode",
        "model_id": "upstage/solar-mini-4-5-free",
        "display_name": "Upstage Solar Mini 4.5 (free)",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "kilocode",
        "model_id": "meta/muse-ember-1.1:free",
        "display_name": "Meta Muse Ember 1.1 (free)",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "kilocode",
        "model_id": "recursive/flint-v1.1:free",
        "display_name": "Recursive Flint v1.1 (free)",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "kilocode",
        "model_id": "scaledown/toolcall:free",
        "display_name": "Scaledown Toolcall (free)",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "kilocode",
        "model_id": "nvidia/nemotron-3.5-super-vl:free",
        "display_name": "NVIDIA Nemotron 3.5 Super VL (free)",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "kilocode",
        "model_id": "z-ai/glm-5.3:free",
        "display_name": "Z.AI GLM 5.3 (free)",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "kilocode",
        "model_id": "nvidia/nemotron-3.5-lightning:free",
        "display_name": "NVIDIA Nemotron 3.5 Lightning (free)",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "kilocode",
        "model_id": "nvidia/nemotron-3-ultra-550b-a55b:free",
        "display_name": "NVIDIA Nemotron 3 Ultra (free)",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "kilocode",
        "model_id": "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free",
        "display_name": "NVIDIA Nemotron 3 Nano Omni (free)",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "kilocode",
        "model_id": "openrouter/free",
        "display_name": "OpenRouter Free Models Router",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "kilocode",
        "model_id": "stealth/glyph-cluster",
        "display_name": "Stealth Glyph Cluster",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "kiro",
        "model_id": "claude-sonnet-4.5",
        "display_name": "Claude Sonnet 4.5",
        "free_type": "recurring-monthly",
        "monthly_tokens": 25000,
        "credit_tokens": 0,
        "tos": "avoid"
    },
    {
        "provider": "kiro",
        "model_id": "claude-haiku-4.5",
        "display_name": "Claude Haiku 4.5",
        "free_type": "recurring-monthly",
        "monthly_tokens": 25000,
        "credit_tokens": 0,
        "tos": "avoid"
    },
    {
        "provider": "kiro",
        "model_id": "deepseek-3.2",
        "display_name": "DeepSeek V3.2",
        "free_type": "recurring-monthly",
        "monthly_tokens": 25000,
        "credit_tokens": 0,
        "tos": "avoid"
    },
    {
        "provider": "kiro",
        "model_id": "minimax-m2.5",
        "display_name": "MiniMax M2.5",
        "free_type": "recurring-monthly",
        "monthly_tokens": 25000,
        "credit_tokens": 0,
        "tos": "avoid"
    },
    {
        "provider": "kiro",
        "model_id": "minimax-m2.1",
        "display_name": "MiniMax M2.1",
        "free_type": "recurring-monthly",
        "monthly_tokens": 25000,
        "credit_tokens": 0,
        "tos": "avoid"
    },
    {
        "provider": "kiro",
        "model_id": "glm-5",
        "display_name": "GLM-5",
        "free_type": "recurring-monthly",
        "monthly_tokens": 25000,
        "credit_tokens": 0,
        "tos": "avoid"
    },
    {
        "provider": "kiro",
        "model_id": "qwen3-coder-next",
        "display_name": "Qwen3 Coder Next",
        "free_type": "recurring-monthly",
        "monthly_tokens": 25000,
        "credit_tokens": 0,
        "tos": "avoid"
    },
    {
        "provider": "modelscope",
        "model_id": "Qwen/Qwen3.5-397B-A17B",
        "display_name": "Qwen3.5 397B A17B (ModelScope)",
        "free_type": "recurring-daily",
        "monthly_tokens": 6000000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "modelscope",
        "model_id": "deepseek-ai/DeepSeek-V4-Pro",
        "display_name": "DeepSeek V4 Pro (ModelScope)",
        "free_type": "recurring-daily",
        "monthly_tokens": 6000000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "monsterapi",
        "model_id": "llama-3-8b-fuse",
        "display_name": "Llama 3 8B Fuse",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "ambiguous"
    },
    {
        "provider": "morph",
        "model_id": "morph-v3-large",
        "display_name": "morph-v3-large",
        "free_type": "recurring-monthly",
        "monthly_tokens": 160000,
        "credit_tokens": 0,
        "tos": "ok"
    },
    {
        "provider": "morph",
        "model_id": "morph-v3-fast",
        "display_name": "morph-v3-fast",
        "free_type": "recurring-monthly",
        "monthly_tokens": 160000,
        "credit_tokens": 0,
        "tos": "ok"
    },
    {
        "provider": "muse-spark-web",
        "model_id": "muse-spark",
        "display_name": "Muse Spark",
        "free_type": "keyless",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "avoid"
    },
    {
        "provider": "muse-spark-web",
        "model_id": "muse-spark-thinking",
        "display_name": "Muse Spark Thinking",
        "free_type": "keyless",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "avoid"
    },
    {
        "provider": "muse-spark-web",
        "model_id": "muse-spark-contemplating",
        "display_name": "Muse Spark Contemplating",
        "free_type": "keyless",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "avoid"
    },
    {
        "provider": "nlpcloud",
        "model_id": "chatdolphin",
        "display_name": "ChatDolphin",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "avoid"
    },
    {
        "provider": "nvidia",
        "model_id": "poolside/laguna-xs-2.1",
        "display_name": "Laguna XS 2.1",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "nvidia",
        "model_id": "nvidia/nemotron-3-ultra-550b-a55b",
        "display_name": "Nemotron 3 Ultra 550B A55B",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "nvidia",
        "model_id": "nvidia/nemotron-3.5-super-vl-120b-a12b",
        "display_name": "Nemotron 3.5 Super VL 120B A12B",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "nvidia",
        "model_id": "nvidia/nemotron-3.5-lightning-30b-a3b",
        "display_name": "Nemotron 3.5 Lightning 30B A3B",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "nvidia",
        "model_id": "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning",
        "display_name": "Nemotron 3 Nano Omni 30B A3B Reasoning",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "nvidia",
        "model_id": "moonshotai/kimi-k3.1-pro",
        "display_name": "Kimi K3.1 Pro",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "nvidia",
        "model_id": "stepfun-ai/step-5-preview",
        "display_name": "Step 5 Preview",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "onomeo",
        "model_id": "auto",
        "display_name": "Auto",
        "free_type": "recurring-daily",
        "monthly_tokens": 3,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "onomeo",
        "model_id": "gemma-4-31b",
        "display_name": "Gemma 4 31B",
        "free_type": "recurring-daily",
        "monthly_tokens": 3,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "onomeo",
        "model_id": "llama-4-scout",
        "display_name": "Llama 4 Scout",
        "free_type": "recurring-daily",
        "monthly_tokens": 3,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "onomeo",
        "model_id": "mistral-small-3.1",
        "display_name": "Mistral Small 3.1",
        "free_type": "recurring-daily",
        "monthly_tokens": 3,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "onomeo",
        "model_id": "glm-4.7-flash",
        "display_name": "GLM 4.7 Flash",
        "free_type": "recurring-daily",
        "monthly_tokens": 3,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "onomeo",
        "model_id": "glm-5.3",
        "display_name": "GLM 5.3",
        "free_type": "recurring-daily",
        "monthly_tokens": 3,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "openrouter",
        "model_id": "google/gemma-4-31b-it:free",
        "display_name": "Gemma 4 31B (free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1200000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "openrouter",
        "model_id": "baidu/ernie-5.5-flash-preview:free",
        "display_name": "Baidu: ERNIE-5.5-Flash-Preview (free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1200000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "openrouter",
        "model_id": "google/gemma-4-26b-a4b-it:free",
        "display_name": "Google: Gemma 4 26B A4B (free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1200000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "openrouter",
        "model_id": "liquid/lfm-3-1.7b:free",
        "display_name": "LiquidAI: LFM3-1.7B (free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1200000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "openrouter",
        "model_id": "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free",
        "display_name": "NVIDIA: Nemotron 3 Nano Omni (free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1200000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "openrouter",
        "model_id": "nvidia/nemotron-3-ultra-550b-a55b:free",
        "display_name": "NVIDIA: Nemotron 3 Ultra (free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1200000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "openrouter",
        "model_id": "nvidia/nemotron-3.5-lightning:free",
        "display_name": "NVIDIA: Nemotron 3.5 Lightning (free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1200000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "openrouter",
        "model_id": "nvidia/nemotron-3.5-super-vl:free",
        "display_name": "NVIDIA: Nemotron 3.5 Super VL (free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1200000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "openrouter",
        "model_id": "particle-ai/particle-1:free",
        "display_name": "Particle AI: Particle-1 (free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1200000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "openrouter",
        "model_id": "recursive/flint-v1.0:free",
        "display_name": "Recursive: Flint (free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1200000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "publicai",
        "model_id": "swiss-ai/apertus-70b-instruct",
        "display_name": "swiss-ai/apertus-70b-instruct",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "publicai",
        "model_id": "aisingapore/Qwen-SEA-LION-v4-32B-IT",
        "display_name": "aisingapore/Qwen-SEA-LION-v4-32B-IT",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "qoder",
        "model_id": "deepseek-v4-pro",
        "display_name": "DeepSeek-V4-Pro",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "sambanova",
        "model_id": "gpt-oss-120b",
        "display_name": "gpt-oss-120b",
        "free_type": "recurring-daily",
        "monthly_tokens": 480000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "sambanova",
        "model_id": "gemma-4-31B-it",
        "display_name": "gemma-4-31B-it",
        "free_type": "recurring-daily",
        "monthly_tokens": 480000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "scaleway",
        "model_id": "qwen3-235b-a22b-instruct-2507",
        "display_name": "Qwen3 235B A22B",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 1000000,
        "tos": "ok"
    },
    {
        "provider": "scaleway",
        "model_id": "mistral-small-3.2-24b-instruct-2506",
        "display_name": "Mistral Small 3.2",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 1000000,
        "tos": "ok"
    },
    {
        "provider": "scaleway",
        "model_id": "gpt-oss-120b",
        "display_name": "GPT-OSS 120B",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 1000000,
        "tos": "ok"
    },
    {
        "provider": "sensenova",
        "model_id": "sensechat",
        "display_name": "SenseChat",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "sparkdesk",
        "model_id": "lite",
        "display_name": "Spark Lite",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "t3-web",
        "model_id": "claude-opus-4",
        "display_name": "Claude Opus 4 (via t3.chat)",
        "free_type": "recurring-daily",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "avoid"
    },
    {
        "provider": "t3-web",
        "model_id": "claude-sonnet-4",
        "display_name": "Claude Sonnet 4 (via t3.chat)",
        "free_type": "recurring-daily",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "avoid"
    },
    {
        "provider": "t3-web",
        "model_id": "claude-haiku-4",
        "display_name": "Claude Haiku 4 (via t3.chat)",
        "free_type": "recurring-daily",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "avoid"
    },
    {
        "provider": "t3-web",
        "model_id": "claude-3.7",
        "display_name": "Claude 3.7 Sonnet (via t3.chat)",
        "free_type": "recurring-daily",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "avoid"
    },
    {
        "provider": "t3-web",
        "model_id": "gpt-5",
        "display_name": "GPT-5 (via t3.chat)",
        "free_type": "recurring-daily",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "avoid"
    },
    {
        "provider": "t3-web",
        "model_id": "gpt-4o",
        "display_name": "GPT-4o (via t3.chat)",
        "free_type": "recurring-daily",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "avoid"
    },
    {
        "provider": "t3-web",
        "model_id": "gpt-4.1",
        "display_name": "GPT-4.1 (via t3.chat)",
        "free_type": "recurring-daily",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "avoid"
    },
    {
        "provider": "t3-web",
        "model_id": "o3",
        "display_name": "o3 (via t3.chat)",
        "free_type": "recurring-daily",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "avoid"
    },
    {
        "provider": "t3-web",
        "model_id": "o4-mini",
        "display_name": "o4-mini (via t3.chat)",
        "free_type": "recurring-daily",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "avoid"
    },
    {
        "provider": "t3-web",
        "model_id": "gemini-2.5-pro",
        "display_name": "Gemini 2.5 Pro (via t3.chat)",
        "free_type": "recurring-daily",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "avoid"
    },
    {
        "provider": "t3-web",
        "model_id": "gemini-2.5-flash",
        "display_name": "Gemini 2.5 Flash (via t3.chat)",
        "free_type": "recurring-daily",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "avoid"
    },
    {
        "provider": "t3-web",
        "model_id": "deepseek-r1",
        "display_name": "DeepSeek R1 (via t3.chat)",
        "free_type": "recurring-daily",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "avoid"
    },
    {
        "provider": "t3-web",
        "model_id": "deepseek-v3",
        "display_name": "DeepSeek V3 (via t3.chat)",
        "free_type": "recurring-daily",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "avoid"
    },
    {
        "provider": "t3-web",
        "model_id": "grok-3",
        "display_name": "Grok 3 (via t3.chat)",
        "free_type": "recurring-daily",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "avoid"
    },
    {
        "provider": "t3-web",
        "model_id": "grok-3-mini",
        "display_name": "Grok 3 Mini (via t3.chat)",
        "free_type": "recurring-daily",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "avoid"
    },
    {
        "provider": "t3-web",
        "model_id": "llama-4-maverick",
        "display_name": "Llama 4 Maverick (via t3.chat)",
        "free_type": "recurring-daily",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "avoid"
    },
    {
        "provider": "t3-web",
        "model_id": "llama-4-scout",
        "display_name": "Llama 4 Scout (via t3.chat)",
        "free_type": "recurring-daily",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "avoid"
    },
    {
        "provider": "t3-web",
        "model_id": "llama-3.3-70b",
        "display_name": "Llama 3.3 70B (via t3.chat)",
        "free_type": "recurring-daily",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "avoid"
    },
    {
        "provider": "t3-web",
        "model_id": "devstral",
        "display_name": "Devstral (via t3.chat)",
        "free_type": "recurring-daily",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "avoid"
    },
    {
        "provider": "t3-web",
        "model_id": "mistral-large",
        "display_name": "Mistral Large (via t3.chat)",
        "free_type": "recurring-daily",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "avoid"
    },
    {
        "provider": "t3-web",
        "model_id": "qwen3-235b",
        "display_name": "Qwen3 235B (via t3.chat)",
        "free_type": "recurring-daily",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "avoid"
    },
    {
        "provider": "t3-web",
        "model_id": "qwen3-32b",
        "display_name": "Qwen3 32B (via t3.chat)",
        "free_type": "recurring-daily",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "avoid"
    },
    {
        "provider": "t3-web",
        "model_id": "kimi-k2",
        "display_name": "Kimi K2 (via t3.chat)",
        "free_type": "recurring-daily",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "avoid"
    },
    {
        "provider": "vertex",
        "model_id": "gemini-3.1-pro-preview",
        "display_name": "Gemini 3.1 Pro Preview (Vertex)",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "vertex",
        "model_id": "gemini-3-flash-preview",
        "display_name": "Gemini 3 Flash Preview (Vertex)",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "vertex",
        "model_id": "gemini-2.5-pro",
        "display_name": "Gemini 2.5 Pro (Vertex)",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "vertex",
        "model_id": "gemini-2.5-flash",
        "display_name": "Gemini 2.5 Flash (Vertex)",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "vertex",
        "model_id": "gemini-2.5-flash-lite",
        "display_name": "Gemini 2.5 Flash-Lite (Vertex)",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "requesty",
        "model_id": "nvidia/nemotron-3.5-lightning-30b-a3b",
        "display_name": "Nemotron 3.5 Lightning 30B",
        "free_type": "recurring-daily",
        "monthly_tokens": 4,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "requesty",
        "model_id": "nvidia/muse-glimmer-30b",
        "display_name": "Muse Glimmer 30B",
        "free_type": "recurring-daily",
        "monthly_tokens": 4,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "requesty",
        "model_id": "nvidia/nemotron-3-ultra-550b-a55b",
        "display_name": "Nemotron 3 Ultra 550B",
        "free_type": "recurring-daily",
        "monthly_tokens": 4,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "requesty",
        "model_id": "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning",
        "display_name": "Nemotron 3 Nano Omni 30B Reasoning",
        "free_type": "recurring-daily",
        "monthly_tokens": 4,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "requesty",
        "model_id": "google/gemma-4-31b-it",
        "display_name": "Gemma 4 31B IT",
        "free_type": "recurring-daily",
        "monthly_tokens": 4,
        "credit_tokens": 0,
        "tos": "ok"
    },
    {
        "provider": "tokenharbor",
        "model_id": "deepseek-v4.1-flash:free",
        "display_name": "DeepSeek V4.1 Flash (Token Harbor free)",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "tokenharbor",
        "model_id": "mimo-v2.6-flash:free",
        "display_name": "MiMo V2.6 Flash (Token Harbor free)",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "navy",
        "model_id": "shared-pool",
        "display_name": "NavyAI free pool (150K tokens/day, shared)",
        "free_type": "recurring-daily",
        "monthly_tokens": 4500000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "navy",
        "model_id": "gemma-4-31b-it",
        "display_name": "Gemma 4 31B IT",
        "free_type": "recurring-daily",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "navy",
        "model_id": "deepseek-v4-flash",
        "display_name": "DeepSeek V4 Flash",
        "free_type": "recurring-daily",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "navy",
        "model_id": "deepseek-chat",
        "display_name": "DeepSeek Chat",
        "free_type": "recurring-daily",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "navy",
        "model_id": "mistral-small-latest",
        "display_name": "Mistral Small",
        "free_type": "recurring-daily",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "aihorde",
        "model_id": "koboldcpp/Apertus-v1.5-8B",
        "display_name": "Apertus v1.5 8B (AI Horde)",
        "free_type": "keyless",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "ok"
    },
    {
        "provider": "aihorde",
        "model_id": "koboldcpp/Llama-3.2-3B-Instruct",
        "display_name": "Llama 3.2 3B Instruct (AI Horde)",
        "free_type": "keyless",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "ok"
    },
    {
        "provider": "aion",
        "model_id": "aion-labs/aion-3.0",
        "display_name": "Aion 3.0",
        "free_type": "recurring-daily",
        "monthly_tokens": 600,
        "credit_tokens": 0,
        "tos": "ok"
    },
    {
        "provider": "aion",
        "model_id": "aion-labs/aion-3.0-mini",
        "display_name": "Aion 3.0 Mini",
        "free_type": "recurring-daily",
        "monthly_tokens": 600,
        "credit_tokens": 0,
        "tos": "ok"
    },
    {
        "provider": "aion",
        "model_id": "aion-labs/aion-2.0",
        "display_name": "Aion 2.0",
        "free_type": "recurring-daily",
        "monthly_tokens": 600,
        "credit_tokens": 0,
        "tos": "ok"
    },
    {
        "provider": "aion",
        "model_id": "aion-labs/aion-rp-llama-3.1-8b",
        "display_name": "Aion RP Llama 3.1 8B",
        "free_type": "recurring-daily",
        "monthly_tokens": 600,
        "credit_tokens": 0,
        "tos": "ok"
    },
    {
        "provider": "aion",
        "model_id": "aion-labs/aion-3.5",
        "display_name": "Aion 3.5",
        "free_type": "recurring-daily",
        "monthly_tokens": 600,
        "credit_tokens": 0,
        "tos": "ok"
    },
    {
        "provider": "aion",
        "model_id": "aion-labs/aion-3.5-mini",
        "display_name": "Aion 3.5 Mini",
        "free_type": "recurring-daily",
        "monthly_tokens": 600,
        "credit_tokens": 0,
        "tos": "ok"
    },
    {
        "provider": "sealion",
        "model_id": "aisingapore/Llama-SEA-LION-v3.5-70B-R",
        "display_name": "Llama SEA-LION v3.5 70B R",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "ok"
    },
    {
        "provider": "sealion",
        "model_id": "aisingapore/Llama-SEA-LION-v3-70B-IT",
        "display_name": "Llama SEA-LION v3 70B IT",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "ok"
    },
    {
        "provider": "sealion",
        "model_id": "aisingapore/Gemma-SEA-LION-v4-27B-IT",
        "display_name": "Gemma SEA-LION v4 27B IT",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "ok"
    },
    {
        "provider": "sealion",
        "model_id": "aisingapore/Qwen-SEA-LION-v4.5-27B-IT",
        "display_name": "Qwen SEA-LION v4.5 27B IT",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "ok"
    },
    {
        "provider": "sealion",
        "model_id": "aisingapore/Qwen-SEA-LION-v4-32B-IT",
        "display_name": "Qwen SEA-LION v4 32B IT",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "ok"
    },
    {
        "provider": "routeway",
        "model_id": "gemma-4-26b-a4b-it-chimerax:free",
        "display_name": "Gemma 4 26b A4b It Chimerax (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 4,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "routeway",
        "model_id": "gemma-4-26b-a4b-it-darksoul:free",
        "display_name": "Gemma 4 26b A4b It Darksoul (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 4,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "routeway",
        "model_id": "gemma-4-26b-a4b-it-luminous:free",
        "display_name": "Gemma 4 26b A4b It Luminous (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 4,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "routeway",
        "model_id": "gemma-4-26b-a4b-it-moonlight:free",
        "display_name": "Gemma 4 26b A4b It Moonlight (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 4,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "routeway",
        "model_id": "gemma-4-26b-a4b-it-musica:free",
        "display_name": "Gemma 4 26b A4b It Musica (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 4,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "routeway",
        "model_id": "minimax-m3.1-flash:free",
        "display_name": "MiniMax: MiniMax M3.1 Flash (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 4,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "routeway",
        "model_id": "gemma-4-26b-a4b-it-meromero:free",
        "display_name": "Gemma 4 26B A4B IT MeroMero (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 4,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "nara",
        "model_id": "agnes-2.5-flash",
        "display_name": "Agnes 2.5 Flash",
        "free_type": "recurring-daily",
        "monthly_tokens": 210000000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "xkiro",
        "model_id": "qwen/qwen3-vl-plus:free",
        "display_name": "Qwen3 VL Plus (xKiro)",
        "free_type": "recurring-daily",
        "monthly_tokens": 15000000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "xkiro",
        "model_id": "sensenova/sensenova-6.8-flash-lite",
        "display_name": "SenseNova 6.8 Flash-Lite (xKiro)",
        "free_type": "recurring-daily",
        "monthly_tokens": 15000000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "xkiro",
        "model_id": "qwen/qwen3.5-flash:free",
        "display_name": "Qwen3.5 Flash (xKiro)",
        "free_type": "recurring-daily",
        "monthly_tokens": 15000000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "xkiro",
        "model_id": "qwen/qwen3.6-plus:free",
        "display_name": "Qwen3.6 Plus (xKiro)",
        "free_type": "recurring-daily",
        "monthly_tokens": 15000000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "xkiro",
        "model_id": "qwen/qwen3.5-397b-a17b:free",
        "display_name": "Qwen3.5 397B A17B (xKiro)",
        "free_type": "recurring-daily",
        "monthly_tokens": 15000000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "xkiro",
        "model_id": "qwen/qwen3.5-omni-flash:free",
        "display_name": "Qwen3.5 Omni Flash (xKiro)",
        "free_type": "recurring-daily",
        "monthly_tokens": 15000000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "xkiro",
        "model_id": "qwen/qwen3.7-plus:free",
        "display_name": "Qwen3.7 Plus (xKiro)",
        "free_type": "recurring-daily",
        "monthly_tokens": 15000000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "xkiro",
        "model_id": "qwen/qwen3.6-max-preview:free",
        "display_name": "Qwen3.6 Max Preview (xKiro)",
        "free_type": "recurring-daily",
        "monthly_tokens": 15000000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "xkiro",
        "model_id": "qwen/qwen3.5-plus:free",
        "display_name": "Qwen3.5 Plus (xKiro)",
        "free_type": "recurring-daily",
        "monthly_tokens": 15000000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "xkiro",
        "model_id": "qwen/qwen3.5-omni-plus:free",
        "display_name": "Qwen3.5 Omni Plus (xKiro)",
        "free_type": "recurring-daily",
        "monthly_tokens": 15000000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "xkiro",
        "model_id": "qwen/qwen3.8-max:free",
        "display_name": "Qwen3.8 Max (xKiro)",
        "free_type": "recurring-daily",
        "monthly_tokens": 15000000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "xkiro",
        "model_id": "qwen/qwen3.7-max:free",
        "display_name": "Qwen3.7 Max (xKiro)",
        "free_type": "recurring-daily",
        "monthly_tokens": 15000000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "xkiro",
        "model_id": "qwen/qwen3.6-27b:free",
        "display_name": "Qwen3.6 27B (xKiro)",
        "free_type": "recurring-daily",
        "monthly_tokens": 15000000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "xkiro",
        "model_id": "qwen/qwen3.6-35b-a3b:free",
        "display_name": "Qwen3.6 35B A3B (xKiro)",
        "free_type": "recurring-daily",
        "monthly_tokens": 15000000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "xkiro",
        "model_id": "qwen/qwen3-max:free",
        "display_name": "Qwen3 Max (xKiro)",
        "free_type": "recurring-daily",
        "monthly_tokens": 15000000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "xkiro",
        "model_id": "qwen/qwen3-coder-plus:free",
        "display_name": "Qwen3 Coder Plus (xKiro)",
        "free_type": "recurring-daily",
        "monthly_tokens": 15000000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "xkiro",
        "model_id": "qwen/qwen-plus-2025-07-28:free",
        "display_name": "Qwen Plus 0728 (xKiro)",
        "free_type": "recurring-daily",
        "monthly_tokens": 15000000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "xkiro",
        "model_id": "qwen/qwen3-omni-flash:free",
        "display_name": "Qwen3 Omni Flash (xKiro)",
        "free_type": "recurring-daily",
        "monthly_tokens": 15000000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "xkiro",
        "model_id": "cohere/aya-expanse-32b",
        "display_name": "Aya Expanse 32B (xKiro)",
        "free_type": "recurring-daily",
        "monthly_tokens": 15000000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "xkiro",
        "model_id": "cohere/aya-vision-32b",
        "display_name": "Aya Vision 32B (xKiro)",
        "free_type": "recurring-daily",
        "monthly_tokens": 15000000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "xkiro",
        "model_id": "cohere/command-a",
        "display_name": "Command A (xKiro)",
        "free_type": "recurring-daily",
        "monthly_tokens": 15000000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "xkiro",
        "model_id": "cohere/command-a-plus",
        "display_name": "Command A+ (xKiro)",
        "free_type": "recurring-daily",
        "monthly_tokens": 15000000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "xkiro",
        "model_id": "cohere/command-a-reasoning",
        "display_name": "Command A Reasoning (xKiro)",
        "free_type": "recurring-daily",
        "monthly_tokens": 15000000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "xkiro",
        "model_id": "cohere/command-a-translate",
        "display_name": "Command A Translate (xKiro)",
        "free_type": "recurring-daily",
        "monthly_tokens": 15000000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "xkiro",
        "model_id": "cohere/command-a-vision",
        "display_name": "Command A Vision (xKiro)",
        "free_type": "recurring-daily",
        "monthly_tokens": 15000000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "xkiro",
        "model_id": "cohere/command-r-08-2024",
        "display_name": "Command R (08-2024) (xKiro)",
        "free_type": "recurring-daily",
        "monthly_tokens": 15000000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "xkiro",
        "model_id": "cohere/command-r-plus-08-2024",
        "display_name": "Command R+ (08-2024) (xKiro)",
        "free_type": "recurring-daily",
        "monthly_tokens": 15000000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "xkiro",
        "model_id": "cohere/command-r7b-12-2024",
        "display_name": "Command R7B (12-2024) (xKiro)",
        "free_type": "recurring-daily",
        "monthly_tokens": 15000000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "xkiro",
        "model_id": "cohere/north-mini-code",
        "display_name": "North Mini Code (xKiro)",
        "free_type": "recurring-daily",
        "monthly_tokens": 15000000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "xkiro",
        "model_id": "cohere/north-small-translate",
        "display_name": "North Small Translate (xKiro)",
        "free_type": "recurring-daily",
        "monthly_tokens": 15000000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "xkiro",
        "model_id": "cohere/tiny-aya-earth",
        "display_name": "Tiny Aya Earth (xKiro)",
        "free_type": "recurring-daily",
        "monthly_tokens": 15000000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "xkiro",
        "model_id": "cohere/tiny-aya-fire",
        "display_name": "Tiny Aya Fire (xKiro)",
        "free_type": "recurring-daily",
        "monthly_tokens": 15000000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "xkiro",
        "model_id": "cohere/tiny-aya-global",
        "display_name": "Tiny Aya Global (xKiro)",
        "free_type": "recurring-daily",
        "monthly_tokens": 15000000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "xkiro",
        "model_id": "cohere/tiny-aya-water",
        "display_name": "Tiny Aya Water (xKiro)",
        "free_type": "recurring-daily",
        "monthly_tokens": 15000000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "xkiro",
        "model_id": "qwen/qwen3.7-flash:free",
        "display_name": "Qwen3.7 Flash (xKiro)",
        "free_type": "recurring-daily",
        "monthly_tokens": 15000000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "xkiro",
        "model_id": "qwen/qwen3.8-max-preview:free",
        "display_name": "Qwen3.8 Max Preview (xKiro)",
        "free_type": "recurring-daily",
        "monthly_tokens": 15000000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "xkiro",
        "model_id": "qwen/qwen3.8-omni-flash:free",
        "display_name": "Qwen3.8 Omni Flash (xKiro)",
        "free_type": "recurring-daily",
        "monthly_tokens": 15000000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "xkiro",
        "model_id": "stealth/big-pickle",
        "display_name": "Big Pickle (xKiro)",
        "free_type": "recurring-daily",
        "monthly_tokens": 15000000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "zylo-api",
        "model_id": "nemotron-3.5-lightning",
        "display_name": "Nemotron 3.5 Lightning",
        "free_type": "recurring-daily",
        "monthly_tokens": 6,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "zylo-api",
        "model_id": "nemotron-3-omni",
        "display_name": "Nemotron 3 Omni",
        "free_type": "recurring-daily",
        "monthly_tokens": 6,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "zylo-api",
        "model_id": "laguna-xs-2.1",
        "display_name": "Laguna XS 2.1",
        "free_type": "recurring-daily",
        "monthly_tokens": 6,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "zylo-api",
        "model_id": "nemotron-3.5-bolt",
        "display_name": "Nemotron 3.5 Bolt",
        "free_type": "recurring-daily",
        "monthly_tokens": 6,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "zylo-api",
        "model_id": "nemotron-3.5-super-vl",
        "display_name": "Nemotron 3.5 Super VL",
        "free_type": "recurring-daily",
        "monthly_tokens": 6,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "zylo-api",
        "model_id": "step-5-preview",
        "display_name": "Step 5 Preview",
        "free_type": "recurring-daily",
        "monthly_tokens": 6,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "zylo-api",
        "model_id": "nemotron-3-ultra",
        "display_name": "Nemotron 3 Ultra",
        "free_type": "recurring-daily",
        "monthly_tokens": 6,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "zylo-api",
        "model_id": "glm-5.3-flash",
        "display_name": "GLM 5.3 Flash",
        "free_type": "recurring-daily",
        "monthly_tokens": 6,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "zylo-api",
        "model_id": "minimax-m3.1-flash",
        "display_name": "MiniMax M3.1 Flash",
        "free_type": "recurring-daily",
        "monthly_tokens": 6,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "zylo-api",
        "model_id": "kimi-k3.1-pro",
        "display_name": "Kimi K3.1 Pro",
        "free_type": "recurring-daily",
        "monthly_tokens": 6,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "gitlawb",
        "model_id": "xiaomi/mimo-v2.6-pro",
        "display_name": "MiMo V2.6 Pro",
        "free_type": "recurring-daily",
        "monthly_tokens": 3,
        "credit_tokens": 0,
        "tos": "ok"
    },
    {
        "provider": "dgrid",
        "model_id": "dgridai/free",
        "display_name": "DGrid Free Models Router",
        "free_type": "recurring-daily",
        "monthly_tokens": 2,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "naga-ac",
        "model_id": "inclusionai/ling-3.2-flash:free",
        "display_name": "Ling 3.2 Flash (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 2,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "naga-ac",
        "model_id": "baidu/ernie-5.5-flash-preview:free",
        "display_name": "ERNIE-5.5-Flash-Preview (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 2,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "naga-ac",
        "model_id": "liquid/lfm-3-1.7b:free",
        "display_name": "LFM3-1.7B (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 2,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "naga-ac",
        "model_id": "particle-ai/particle-1:free",
        "display_name": "Particle-1 (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 2,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "naga-ac",
        "model_id": "recursive/flint-v1.0:free",
        "display_name": "Flint (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 2,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "naga-ac",
        "model_id": "nvidia/nemotron-3.5-super-vl:free",
        "display_name": "Nemotron 3.5 Super VL (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 2,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "naga-ac",
        "model_id": "dots-studio/dots-3-note-preview:free",
        "display_name": "Dots3 Note Preview (free) (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 2,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "naga-ac",
        "model_id": "nvidia/nemotron-3.5-lightning:free",
        "display_name": "Nemotron 3.5 Lightning (free) (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 2,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "naga-ac",
        "model_id": "nvidia/nemotron-3-ultra-550b-a55b:free",
        "display_name": "Nemotron 3 Ultra (free) (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 2,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "naga-ac",
        "model_id": "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free",
        "display_name": "Nemotron 3 Nano Omni (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 2,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "naga-ac",
        "model_id": "google/gemma-4-26b-a4b-it:free",
        "display_name": "Gemma 4 26B A4B  (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 2,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "naga-ac",
        "model_id": "google/gemma-4-31b-it:free",
        "display_name": "Gemma 4 31B (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 2,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "naga-ac",
        "model_id": "google/gemini-2.5-flash:free",
        "display_name": "Gemini 2.5 Flash (Free) (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 2,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "meganova-ai",
        "model_id": "mistralai/Mistral-Small-3.2-24B-Instruct-2506",
        "display_name": "Mistral Small 3.2 24B Instruct",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "meganova-ai",
        "model_id": "meganova-ai/manta-mini-1.0",
        "display_name": "Manta Mini 1.0",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "meganova-ai",
        "model_id": "meganova-ai/manta-flash-1.0",
        "display_name": "Manta Flash 1.0",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "meganova-ai",
        "model_id": "Steelskull/L3.3-MS-Nevoria-70b",
        "display_name": "L3.3 MS Nevoria 70B",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "meganova-ai",
        "model_id": "Sao10K/L3-70B-Euryale-v2.1",
        "display_name": "L3 70B Euryale v2.1",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "meganova-ai",
        "model_id": "Sao10K/L3-8B-Stheno-v3.2",
        "display_name": "L3 8B Stheno v3.2",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "meganova-ai",
        "model_id": "BruhzWater/Sapphira-L3.3-70b-0.1",
        "display_name": "Sapphira L3.3 70B 0.1",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "meganova-ai",
        "model_id": "FallenMerick/MN-Violet-Lotus-12B",
        "display_name": "MN Violet Lotus 12B",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "free-ai",
        "model_id": "qwen7b",
        "display_name": "Qwen 3.6 35B",
        "free_type": "recurring-daily",
        "monthly_tokens": 800,
        "credit_tokens": 0,
        "tos": "ok"
    },
    {
        "provider": "free-ai",
        "model_id": "qwen-coder",
        "display_name": "Qwen 3.6 35B",
        "free_type": "recurring-daily",
        "monthly_tokens": 800,
        "credit_tokens": 0,
        "tos": "ok"
    },
    {
        "provider": "free-ai",
        "model_id": "qwen3-coder",
        "display_name": "Qwen 3.6 35B",
        "free_type": "recurring-daily",
        "monthly_tokens": 800,
        "credit_tokens": 0,
        "tos": "ok"
    },
    {
        "provider": "free-ai",
        "model_id": "deepseek-r1",
        "display_name": "Qwen 3.6 35B Thinking",
        "free_type": "recurring-daily",
        "monthly_tokens": 800,
        "credit_tokens": 0,
        "tos": "ok"
    },
    {
        "provider": "free-ai",
        "model_id": "mistral",
        "display_name": "Qwen 3.6 35B",
        "free_type": "recurring-daily",
        "monthly_tokens": 800,
        "credit_tokens": 0,
        "tos": "ok"
    },
    {
        "provider": "free-ai",
        "model_id": "qwen3-8b",
        "display_name": "Qwen 3.6 35B",
        "free_type": "recurring-daily",
        "monthly_tokens": 800,
        "credit_tokens": 0,
        "tos": "ok"
    },
    {
        "provider": "free-ai",
        "model_id": "deepseek-r1-7b",
        "display_name": "Qwen 3.6 35B Thinking",
        "free_type": "recurring-daily",
        "monthly_tokens": 800,
        "credit_tokens": 0,
        "tos": "ok"
    },
    {
        "provider": "free-ai",
        "model_id": "qwen-vl",
        "display_name": "Qwen 3.6 35B",
        "free_type": "recurring-daily",
        "monthly_tokens": 800,
        "credit_tokens": 0,
        "tos": "ok"
    },
    {
        "provider": "free-ai",
        "model_id": "qwen25-vl",
        "display_name": "Qwen 3.6 35B",
        "free_type": "recurring-daily",
        "monthly_tokens": 800,
        "credit_tokens": 0,
        "tos": "ok"
    },
    {
        "provider": "free-ai",
        "model_id": "moondream2",
        "display_name": "Moondream 2",
        "free_type": "recurring-daily",
        "monthly_tokens": 800,
        "credit_tokens": 0,
        "tos": "ok"
    },
    {
        "provider": "kenari",
        "model_id": "beam-1-0:free",
        "display_name": "Beam 1.0",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "kenari",
        "model_id": "ernie-5-5-flash-preview:free",
        "display_name": "ERNIE 5.5 Flash Preview",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "kenari",
        "model_id": "flint-v1-0:free",
        "display_name": "Flint 1.0",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "kenari",
        "model_id": "glm-4-6v-flash:free",
        "display_name": "GLM-4.6V-Flash",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "kenari",
        "model_id": "glm-4-7-flash:free",
        "display_name": "GLM-4.7-Flash",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "kenari",
        "model_id": "hy4-flash:free",
        "display_name": "Hy4 Flash",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "kenari",
        "model_id": "laguna-xs-2-1:free",
        "display_name": "Laguna XS 2.1",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "kenari",
        "model_id": "lfm-3-1-7b:free",
        "display_name": "LFM3 1.7B",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "kenari",
        "model_id": "longcat-2-5:free",
        "display_name": "LongCat 2.5",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "kenari",
        "model_id": "nemotron-3-5-lightning:free",
        "display_name": "Nemotron 3.5 Lightning",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "kenari",
        "model_id": "nemotron-3-5-super-vl:free",
        "display_name": "Nemotron 3.5 Super VL",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "kenari",
        "model_id": "nemotron-3-nano-omni-30b-a3b-reasoning:free",
        "display_name": "Nemotron 3 Nano Omni 30B A3B Reasoning",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "kenari",
        "model_id": "nemotron-3-ultra-550b-a55b:free",
        "display_name": "Nemotron 3 Ultra 550B A55B",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "kenari",
        "model_id": "particle-1:free",
        "display_name": "Particle-1",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "kenari",
        "model_id": "solar-mini4:free",
        "display_name": "Solar Mini4",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "gizmo",
        "model_id": "baidu/ernie-5.5-flash-preview:free",
        "display_name": "ERNIE-5.5-Flash-Preview (free)",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "gizmo",
        "model_id": "liquid/lfm-3-1.7b:free",
        "display_name": "LFM3-1.7B (free)",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "gizmo",
        "model_id": "nvidia/nemotron-3-ultra-550b-a55b:free",
        "display_name": "Nemotron 3 Ultra (free)",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "gizmo",
        "model_id": "nvidia/nemotron-3.5-lightning:free",
        "display_name": "Nemotron 3.5 Lightning (free)",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "gizmo",
        "model_id": "particle-ai/particle-1:free",
        "display_name": "Particle-1 (free)",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "gizmo",
        "model_id": "recursive/flint-v1.0:free",
        "display_name": "Flint (free)",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "kiosapi",
        "model_id": "aisingapore/sea-lion-27b",
        "display_name": "SEA-LION 27B",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "kiosapi",
        "model_id": "google/gemma-4-26b",
        "display_name": "Gemma 4 26B",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "kiosapi",
        "model_id": "zai/glm-4.7-flash",
        "display_name": "GLM 4.7 Flash",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "plugsky",
        "model_id": "plugsky-lite",
        "display_name": "Plugsky Lite",
        "free_type": "recurring-daily",
        "monthly_tokens": 7,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "plugsky",
        "model_id": "plugsky-micro",
        "display_name": "Plugsky Micro",
        "free_type": "recurring-daily",
        "monthly_tokens": 7,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "septor",
        "model_id": "aya-expanse-32b-free",
        "display_name": "Aya Expanse 32B (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "septor",
        "model_id": "aya-vision-32b-free",
        "display_name": "Aya Vision 32B (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "septor",
        "model_id": "codestral-2508-free",
        "display_name": "Codestral 25.08 (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "septor",
        "model_id": "command-a-free",
        "display_name": "Command A (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "septor",
        "model_id": "command-a-plus-free",
        "display_name": "Command A+ (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "septor",
        "model_id": "command-a-reasoning-free",
        "display_name": "Command A Reasoning (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "septor",
        "model_id": "command-a-translate-free",
        "display_name": "Command A Translate (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "septor",
        "model_id": "command-a-vision-free",
        "display_name": "Command A Vision (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "septor",
        "model_id": "command-r-08-2024-free",
        "display_name": "Command R (08-2024) (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "septor",
        "model_id": "command-r-plus-08-2024-free",
        "display_name": "Command R+ (08-2024) (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "septor",
        "model_id": "command-r7b-12-2024-free",
        "display_name": "Command R7B (12-2024) (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "septor",
        "model_id": "deepseek-v4-flash-free",
        "display_name": "DeepSeek V4 Flash (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "septor",
        "model_id": "deepseek-v4.1-flash-free",
        "display_name": "DeepSeek V4.1 Flash (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "septor",
        "model_id": "dolphin-mistral-24b-venice-edition-free",
        "display_name": "Dolphin Mistral 24B Venice Edition free",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "septor",
        "model_id": "gemma-4-31b-it-free",
        "display_name": "Gemma 4 31B IT (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "septor",
        "model_id": "glm-5.3-flash-free",
        "display_name": "GLM 5.3 Flash (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "septor",
        "model_id": "gpt-oss-120b-free",
        "display_name": "GPT-OSS 120B (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "septor",
        "model_id": "hermes-3-llama-3.1-405b-free",
        "display_name": "Hermes 3 Llama 3.1 405B free",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "septor",
        "model_id": "kimi-k2.5-free",
        "display_name": "Kimi K2.5 (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "septor",
        "model_id": "laguna-s-2.1-free",
        "display_name": "Laguna S 2.1 (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "septor",
        "model_id": "llama-3.2-1b-instruct-free",
        "display_name": "Llama 3.2 1B Instruct (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "septor",
        "model_id": "mimo-v2.6-flash-free",
        "display_name": "MiMo V2.6 Flash (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "septor",
        "model_id": "minimax-m2-free",
        "display_name": "MiniMax M2 (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "septor",
        "model_id": "minimax-m2.5-free",
        "display_name": "Minimax m2.5 free",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "septor",
        "model_id": "minimax-m3-free",
        "display_name": "MiniMax M3 (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "septor",
        "model_id": "ministral-14b-2512-free",
        "display_name": "Ministral 3 14B (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "septor",
        "model_id": "ministral-3b-2512-free",
        "display_name": "Ministral 3 3B (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "septor",
        "model_id": "ministral-8b-2512-free",
        "display_name": "Ministral 3 8B (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "septor",
        "model_id": "mistral-large-2512-free",
        "display_name": "Mistral Large 3 (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "septor",
        "model_id": "mistral-medium-3-5-free",
        "display_name": "Mistral Medium 3.5 (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "septor",
        "model_id": "mistral-small-2603-free",
        "display_name": "Mistral Small 4 (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "septor",
        "model_id": "north-mini-code-free",
        "display_name": "North Mini Code (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "septor",
        "model_id": "north-small-translate-free",
        "display_name": "North Small Translate (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "septor",
        "model_id": "qwen3-coder-free",
        "display_name": "Qwen3 Coder free",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "septor",
        "model_id": "qwen3-next-80b-a3b-instruct-free",
        "display_name": "Qwen3 next 80B a3b Instruct free",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "septor",
        "model_id": "qwen3.7-max-free",
        "display_name": "Qwen3.7 Max (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "septor",
        "model_id": "qwen3.7-plus-free",
        "display_name": "Qwen3.7 Plus (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "septor",
        "model_id": "qwen3.8-27b-free",
        "display_name": "Qwen3.8 27B (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "septor",
        "model_id": "qwen3.8-flash-free",
        "display_name": "Qwen3.8 Flash (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "septor",
        "model_id": "qwen3.8-max-free",
        "display_name": "Qwen3.8 Max (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "septor",
        "model_id": "qwen3.8-omni-flash-free",
        "display_name": "Qwen3.8 Omni Flash (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "septor",
        "model_id": "sensenova-6.8-flash-lite-free",
        "display_name": "SenseNova 6.8 Flash-Lite (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "septor",
        "model_id": "step-3.5-flash-free",
        "display_name": "Step 3.5 Flash (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "septor",
        "model_id": "tiny-aya-earth-free",
        "display_name": "Tiny Aya Earth (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "septor",
        "model_id": "tiny-aya-fire-free",
        "display_name": "Tiny Aya Fire (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "septor",
        "model_id": "tiny-aya-global-free",
        "display_name": "Tiny Aya Global (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "septor",
        "model_id": "tiny-aya-water-free",
        "display_name": "Tiny Aya Water (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "meldport",
        "model_id": "deepseek-v4.1-flash-1017:free",
        "display_name": "DeepSeek V4.1 Flash 1017 (Free)",
        "free_type": "recurring-monthly",
        "monthly_tokens": 3,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "meldport",
        "model_id": "deepseek-v4.1-flash:free",
        "display_name": "DeepSeek V4.1 Flash (Free)",
        "free_type": "recurring-monthly",
        "monthly_tokens": 3,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "meldport",
        "model_id": "glm-5.3-flash:free",
        "display_name": "GLM 5.3 Flash (Free)",
        "free_type": "recurring-monthly",
        "monthly_tokens": 3,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "meldport",
        "model_id": "gpt-5.6-luna:free",
        "display_name": "GPT 5.6 Luna (Free)",
        "free_type": "recurring-monthly",
        "monthly_tokens": 3,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "meldport",
        "model_id": "gpt-6-luna:free",
        "display_name": "GPT 6 Luna (Free)",
        "free_type": "recurring-monthly",
        "monthly_tokens": 3,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "meldport",
        "model_id": "mistral-medium-3.5:free",
        "display_name": "Mistral Medium 3.5 (Free)",
        "free_type": "recurring-monthly",
        "monthly_tokens": 3,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "lucidity",
        "model_id": "baidu/ernie-5.5-flash-preview:free",
        "display_name": "ERNIE 5.5 Flash Preview (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "lucidity",
        "model_id": "google/gemma-4-26b-a4b-it:free",
        "display_name": "Gemma 4 26B A4B IT (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "lucidity",
        "model_id": "liquid/lfm-3-1.7b:free",
        "display_name": "LFM 3 1.7B (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "lucidity",
        "model_id": "nvidia/nemotron-3-ultra-550b-a55b:free",
        "display_name": "Nemotron 3 Ultra 550B A55B (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "lucidity",
        "model_id": "nvidia/nemotron-3.5-lightning:free",
        "display_name": "Nemotron 3.5 Lightning (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "lucidity",
        "model_id": "nvidia/nemotron-3.5-super-vl:free",
        "display_name": "Nemotron 3.5 Super VL (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "lucidity",
        "model_id": "particle-ai/particle-1:free",
        "display_name": "Particle 1 (Free)",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "lucidity",
        "model_id": "lucidityai/synth-2.5-flash",
        "display_name": "Synth 2.5 Flash",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "anyapi",
        "model_id": "qwen/qwen3.8-27b:free",
        "display_name": "Qwen3.8 27B (Free)",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "anyapi",
        "model_id": "inclusionai/ling-3.0-flash-fin:free",
        "display_name": "Ling 3.0 Flash Fin (Free)",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "anyapi",
        "model_id": "inclusionai/ling-3.0-flash-sante:free",
        "display_name": "Ling 3.0 Flash Sante (Free)",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "empiriolabs",
        "model_id": "glm-4-7-flash",
        "display_name": "GLM-4.7 Flash",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "empiriolabs",
        "model_id": "glm-4-5-flash",
        "display_name": "GLM-4.5 Flash",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "empiriolabs",
        "model_id": "glm-4-6v-flash",
        "display_name": "GLM-4.6V Flash",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "llm-kiwi",
        "model_id": "auto",
        "display_name": "LLM.Kiwi Auto",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "mixlayer",
        "model_id": "qwen/qwen3.5-4b-free",
        "display_name": "Qwen 3.5 4B (Free)",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "ok"
    },
    {
        "provider": "opper",
        "model_id": "gemini/gemma-4-26b-moe",
        "display_name": "Gemma 4 26B A4B IT",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "ok"
    },
    {
        "provider": "opper",
        "model_id": "gemini/gemma-4-31b",
        "display_name": "Gemma 4 31B IT",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "ok"
    },
    {
        "provider": "opper",
        "model_id": "poolside/laguna-s-2.1",
        "display_name": "Laguna S 2.1",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "ok"
    },
    {
        "provider": "opper",
        "model_id": "poolside/laguna-xs-2.1",
        "display_name": "Laguna XS 2.1",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "ok"
    },
    {
        "provider": "typhoon",
        "model_id": "typhoon-v2.5-30b-a3b-instruct",
        "display_name": "Typhoon v2.5 30B A3B Instruct",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "zai",
        "model_id": "glm-4.7-flash",
        "display_name": "GLM 4.7 Flash",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "zai",
        "model_id": "glm-4.5-flash",
        "display_name": "GLM 4.5 Flash",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "zai",
        "model_id": "glm-4.6v-flash",
        "display_name": "GLM 4.6V Flash",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "dahl",
        "model_id": "MiniMaxAI/MiniMax-M2.7",
        "display_name": "MiniMax M2.7",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 100,
        "tos": "caution"
    },
    {
        "provider": "dahl",
        "model_id": "deepseek-ai/DeepSeek-V4-Flash-0731",
        "display_name": "DeepSeek V4 Flash",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 100,
        "tos": "caution"
    },
    {
        "provider": "dahl",
        "model_id": "zai-org/GLM-5.3-Flash",
        "display_name": "GLM 5.3 Flash",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 100,
        "tos": "caution"
    },
    {
        "provider": "gonkarouter",
        "model_id": "zai-org/GLM-5.3-Flash",
        "display_name": "GLM 5.3 Flash",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 1,
        "tos": "caution"
    },
    {
        "provider": "gonkarouter",
        "model_id": "deepseek-ai/DeepSeek-V4-Flash-0731",
        "display_name": "DeepSeek V4 Flash",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 1,
        "tos": "caution"
    },
    {
        "provider": "gonkarouter",
        "model_id": "MiniMaxAI/MiniMax-M2.7",
        "display_name": "MiniMax M2.7",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 1,
        "tos": "caution"
    },
    {
        "provider": "regolo",
        "model_id": "gpt-oss-120b",
        "display_name": "GPT OSS 120B",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 30,
        "tos": "ok"
    },
    {
        "provider": "synap",
        "model_id": "qwen3-coder-30b",
        "display_name": "Qwen3 Coder 30B",
        "free_type": "recurring-daily",
        "monthly_tokens": 900,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "bee-heossi",
        "model_id": "bee-cell",
        "display_name": "Bee Cell",
        "free_type": "recurring-monthly",
        "monthly_tokens": 2,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "miapi",
        "model_id": "miapi-grounded",
        "display_name": "MIAPI Grounded",
        "free_type": "recurring-monthly",
        "monthly_tokens": 80,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "aihubmix",
        "model_id": "coding-kimi-k3-free",
        "display_name": "Coding Kimi K3 (Free)",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "infron",
        "model_id": "z-ai/glm-5.3:free",
        "display_name": "GLM 5.3 (Free)",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "zro",
        "model_id": "deepseek-v4.1-flash",
        "display_name": "DeepSeek V4.1 Flash",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "ok"
    },
    {
        "provider": "inferbase",
        "model_id": "auto",
        "display_name": "Inferbase Auto",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "jamaibase",
        "model_id": "ellm/meta-llama/Llama-3.1-8B-Instruct",
        "display_name": "ELLM Meta Llama 3.1 8B",
        "free_type": "recurring-monthly",
        "monthly_tokens": 3,
        "credit_tokens": 0,
        "tos": "ambiguous"
    },
    {
        "provider": "alibaba",
        "model_id": "qwen3.8-max",
        "display_name": "Qwen 3.8 Max",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 1,
        "tos": "caution"
    },
    {
        "provider": "alibaba",
        "model_id": "qwen3.7-plus",
        "display_name": "Qwen 3.7 Plus",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 1,
        "tos": "caution"
    },
    {
        "provider": "alibaba-cn",
        "model_id": "qwen3.8-max",
        "display_name": "Qwen 3.8 Max",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 1,
        "tos": "caution"
    },
    {
        "provider": "alibaba-cn",
        "model_id": "qwen3.7-plus",
        "display_name": "Qwen 3.7 Plus",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 1,
        "tos": "caution"
    },
    {
        "provider": "alibaba-cn",
        "model_id": "kimi-k2.7-code",
        "display_name": "Kimi K2.7 Code",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 1,
        "tos": "caution"
    },
    {
        "provider": "gigachat",
        "model_id": "GigaChat-2-Pro",
        "display_name": "GigaChat 2 Pro",
        "free_type": "recurring-monthly",
        "monthly_tokens": 3,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "gigachat",
        "model_id": "GigaChat-2-Max",
        "display_name": "GigaChat 2 Max",
        "free_type": "recurring-monthly",
        "monthly_tokens": 2,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "bigmodel",
        "model_id": "glm-4.7-flash",
        "display_name": "GLM-4.7-Flash",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "bigmodel",
        "model_id": "glm-4-flash-250414",
        "display_name": "GLM-4-Flash-250414",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "bigmodel",
        "model_id": "glm-z1-flash",
        "display_name": "GLM-Z1-Flash",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "bigmodel",
        "model_id": "glm-4.6v-flash",
        "display_name": "GLM-4.6V-Flash",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "bigmodel",
        "model_id": "glm-4v-flash",
        "display_name": "GLM-4V-Flash",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "bigmodel",
        "model_id": "glm-4.1v-thinking-flash",
        "display_name": "GLM-4.1V-Thinking-Flash",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "crazyrouter",
        "model_id": "gpt-4o-mini",
        "display_name": "GPT-4o Mini (signup credit)",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "dreamprompting",
        "model_id": "auto",
        "display_name": "DreamPrompting Auto",
        "free_type": "recurring-daily",
        "monthly_tokens": 15000000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "rewind",
        "model_id": "qwen/qwen3.5-9b",
        "display_name": "Qwen3.5-9B",
        "free_type": "recurring-daily",
        "monthly_tokens": 150000,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "siliconflow-cn",
        "model_id": "Qwen/Qwen3.5-4B",
        "display_name": "Qwen3.5-4B (identity verified)",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "siliconflow-cn",
        "model_id": "Qwen/Qwen3.5-9B",
        "display_name": "Qwen3.5-9B (signup credit)",
        "free_type": "one-time-initial",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "hanzo",
        "model_id": "enso-auto",
        "display_name": "Enso Auto",
        "free_type": "recurring-daily",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "nabh-cloud",
        "model_id": "gpt-oss-20b",
        "display_name": "GPT OSS 20B (Free Tier)",
        "free_type": "recurring-daily",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    },
    {
        "provider": "merkium",
        "model_id": "ganymede-1.1",
        "display_name": "Ganymede 1.1",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "ok"
    },
    {
        "provider": "merkium",
        "model_id": "pluto-1.2-flash",
        "display_name": "Pluto 1.2 Flash",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "ok"
    },
    {
        "provider": "merkium",
        "model_id": "pluto-1.2-pro",
        "display_name": "Pluto 1.2 Pro",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "ok"
    },
    {
        "provider": "merkium",
        "model_id": "ceres-1.0",
        "display_name": "Ceres 1.0",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "ok"
    },
    {
        "provider": "merkium",
        "model_id": "ceres-1.0-pro",
        "display_name": "Ceres 1.0 Pro",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "ok"
    },
    {
        "provider": "merkium",
        "model_id": "pluto-1.1-flash",
        "display_name": "Pluto 1.1 Flash",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "ok"
    },
    {
        "provider": "merkium",
        "model_id": "pluto-1.1-pro",
        "display_name": "Pluto 1.1 Pro",
        "free_type": "recurring-uncapped",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "ok"
    },
    {
        "provider": "gonka-broker",
        "model_id": "MiniMaxAI/MiniMax-M2.7",
        "display_name": "MiniMax-M2.7",
        "free_type": "recurring-monthly",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "ok"
    },
    {
        "provider": "gonka-broker",
        "model_id": "deepseek-ai/DeepSeek-V4-Flash-0731",
        "display_name": "DeepSeek-V4-Flash-0731",
        "free_type": "recurring-monthly",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "ok"
    },
    {
        "provider": "gonka-broker",
        "model_id": "zai-org/GLM-5.3-Flash",
        "display_name": "GLM-5.3-Flash",
        "free_type": "recurring-monthly",
        "monthly_tokens": 1,
        "credit_tokens": 0,
        "tos": "ok"
    },
    {
        "provider": "moondream",
        "model_id": "moondream3.1-9B-A2B",
        "display_name": "Moondream 3.1 9B A2B",
        "free_type": "recurring-credit",
        "monthly_tokens": 0,
        "credit_tokens": 0,
        "tos": "caution"
    }
]

FREE_PROVIDER_KEYS = {p["provider_key"] for p in PROVIDER_PRESETS if p.get("is_free_tier")}
PRESETS_BY_KEY = {p["provider_key"]: p for p in PROVIDER_PRESETS}

def is_free_model(provider: str, model_id: str) -> bool:
    """Return True if a provider/model pair is known free-tier."""
    p = (provider or "").strip().lower()
    m = (model_id or "").strip()
    if p in ("ollama", "lmstudio", "ollama_chat"):
        return True
    if ":free" in m.lower():
        return True
    for row in FREE_MODEL_CATALOG:
        if row["provider"] == p and row["model_id"] == m:
            return True
    return False

# Models known to accept OpenAI-style `image_url` content parts, as (provider, model_id).
# Deliberately explicit: a model that is not listed is treated as text-only and skipped
# for image requests, because an upstream that rejects the image costs a failed attempt
# and a cooldown. Add a model here once its endpoint has taken an image_url part.
#   - openrouter rows: input modalities read from openrouter.ai/api/v1/models.
#   - gemini / vertex rows: Gemini models take image input by design, data URLs included.
#   - nvidia rows: the Nemotron families OpenRouter lists with image input.
#   - Cohere's and Zhipu's `-vision` / `v` models are their vision-language lines.
VISION_MODEL_ALLOWLIST = {
    ("openrouter", "google/gemma-4-31b-it:free"),
    ("openrouter", "google/gemma-4-26b-a4b-it:free"),
    ("openrouter", "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free"),
    ("openrouter", "nvidia/nemotron-3.5-super-vl:free"),
    ("openrouter", "particle-ai/particle-1:free"),
    ("gemini", "gemini-2.0-flash"),
    ("gemini", "gemini-2.0-flash-lite"),
    ("gemini", "gemini-2.5-flash"),
    ("gemini", "gemini-2.5-flash-lite"),
    ("gemini", "gemini-3-flash-preview"),
    ("gemini", "gemini-3.1-flash-lite"),
    ("gemini", "gemini-3.5-flash-lite"),
    ("gemini", "gemini-3.6-flash"),
    ("gemini", "gemini-3.8-flash"),
    ("vertex", "gemini-2.5-flash"),
    ("vertex", "gemini-2.5-flash-lite"),
    ("vertex", "gemini-2.5-pro"),
    ("vertex", "gemini-3-flash-preview"),
    ("vertex", "gemini-3.1-pro-preview"),
    ("nvidia", "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning"),
    ("nvidia", "nvidia/nemotron-3.5-super-vl-120b-a12b"),
    ("cohere", "command-a-vision-07-2025"),
    ("zai", "glm-4.6v-flash"),
    ("bigmodel", "glm-4.6v-flash"),
    ("bigmodel", "glm-4v-flash"),
    ("bigmodel", "glm-4.1v-thinking-flash"),
}

def supports_vision(provider: str, model_id: str) -> bool:
    """Return True if the provider/model pair is on the explicit vision allowlist."""
    return ((provider or "").strip().lower(), (model_id or "").strip()) in VISION_MODEL_ALLOWLIST

def estimate_paid_equivalent(prompt_tokens: int, completion_tokens: int) -> float:
    """Conservative USD estimate of what a paid equivalent model would cost."""
    return round(
        (max(0, prompt_tokens) / 1_000_000.0) * DEFAULT_PAID_EQUIV_PER_1M_INPUT
        + (max(0, completion_tokens) / 1_000_000.0) * DEFAULT_PAID_EQUIV_PER_1M_OUTPUT,
        6,
    )
