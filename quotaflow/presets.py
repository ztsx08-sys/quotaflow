"""Built-in presets for popular free-tier, OpenAI-compatible providers.

Quotas change often; presets only carry endpoints and sensible defaults.
Always confirm current limits on the provider's own pricing page.
"""
PRESETS = {
    "amd-token-factory": {
        "base_url": "https://developer.amd.com.cn/radeon/api/v1",
        "model": "DeepSeek-V4.1-Flash",
        "api_key_env": "AMD_TOKEN_FACTORY_API_KEY",
        "daily_usd": 5.0,
        "note": "AMD Radeon Cloud (China). Daily cost cap, resets midnight CST.",
    },
    "dashscope": {
        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "model": "qwen-flash",
        "api_key_env": "DASHSCOPE_API_KEY",
        "note": "Alibaba Cloud Bailian, OpenAI-compatible mode.",
    },
    "gemini": {
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai",
        "model": "gemini-3.5-flash-lite",
        "api_key_env": "GEMINI_API_KEY",
        "daily_requests": 500,
        "note": "Google AI Studio free tier via the OpenAI-compatible endpoint.",
    },
    "groq": {
        "base_url": "https://api.groq.com/openai/v1",
        "model": "llama-3.3-70b-versatile",
        "api_key_env": "GROQ_API_KEY",
        "note": "Groq free tier, very fast inference.",
    },
    "openrouter": {
        "base_url": "https://openrouter.ai/api/v1",
        "model": "openrouter/free",
        "api_key_env": "OPENROUTER_API_KEY",
        "note": "OpenRouter free-model router.",
    },
    "zai": {
        "base_url": "https://api.z.ai/api/paas/v4",
        "model": "glm-4.7-flash",
        "api_key_env": "ZAI_API_KEY",
        "note": "Z.AI (Zhipu) GLM Flash free tier.",
    },
}
