"""Example: translate a batch of headlines, spreading load across free tiers.

    AMD_TOKEN_FACTORY_API_KEY=... GEMINI_API_KEY=... python examples/translate_batch.py
"""
from quotaflow import QuotaFlow, Provider

flow = QuotaFlow([
    Provider.from_preset("amd-token-factory", daily_usd=5.0),
    Provider.from_preset("gemini", daily_requests=500),
    Provider.from_preset("groq"),
])

headlines = [
    "Bitcoin ETF inflows hit a weekly record",
    "Ethereum upgrade ships to mainnet",
]
for h in headlines:
    r = flow.chat(f"Translate to Simplified Chinese, headline style only: {h}")
    print(f"{h}\n  -> {r.text.strip()}  [{r.provider}]")
print(flow.usage())
