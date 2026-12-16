# QuotaFlow

**A daily-quota-aware router for free-tier LLM APIs.** Zero dependencies, pure Python 3.9+.

Every AI provider gives away a small free tier — a few hundred requests here,
a few dollars of daily credit there. Used one at a time, each runs dry by
lunchtime. QuotaFlow stacks your own free keys behind one call: it tracks
each provider's daily budget locally, routes to the first provider with quota
left, and fails over automatically on rate limits, outages and timeouts.

Built from running a real multi-provider setup (news translation, batch
classification, drafting) across AMD Token Factory, Alibaba Bailian, Gemini
and friends — where the daily question is never "which model is best" but
"which key still has quota".

## Features

- **Daily budgets per provider** — cap by requests, tokens, or USD cost;
  usage is kept in a tiny local JSON ledger and resets at midnight.
- **Automatic failover** — 429s trigger a cooldown, 5xx and network errors
  move to the next provider, and every attempt is reported back.
- **Presets for free tiers** — AMD Radeon Token Factory, Alibaba DashScope
  (Bailian), Google Gemini, Groq, OpenRouter, Z.AI. Any other
  OpenAI-compatible endpoint works too.
- **Zero dependencies** — standard library only; drop it into any script.
- **CLI included** — `quotaflow ask`, `quotaflow providers`, `quotaflow usage`.

## Quick start

```bash
git clone https://github.com/ztsx08-sys/quotaflow.git
cd quotaflow
export AMD_TOKEN_FACTORY_API_KEY=...   # your own free key
export GEMINI_API_KEY=...
python -m quotaflow.cli ask "Explain daily quotas in one sentence"
python -m quotaflow.cli usage
```

Or as a library:

```python
from quotaflow import QuotaFlow, Provider

flow = QuotaFlow([
    Provider.from_preset("amd-token-factory", daily_usd=5.0),
    Provider.from_preset("gemini", daily_requests=500),
    Provider.from_preset("groq"),
])

result = flow.chat("Translate to Chinese: quota-aware routing")
print(result.text, "via", result.provider)
print(flow.usage())
```

Custom provider (any OpenAI-compatible API):

```python
Provider(name="mine", base_url="https://api.example.com/v1",
         model="some-model", api_key_env="MY_API_KEY", daily_tokens=1_000_000)
```

## How it works

1. Providers are tried in the order you list them.
2. A provider is skipped when it has no key, is cooling down after a 429,
   or has hit its local daily budget.
3. Successful calls record requests, tokens and reported cost in
   `~/.quotaflow/ledger.json` (override with `QUOTAFLOW_LEDGER`).
4. If every provider fails, `AllProvidersExhausted` carries the full
   attempt log so you can see exactly why.

Local budgets are a guardrail, not a replacement for provider limits —
free-tier terms change often, so confirm current quotas on each provider's
own pricing page. Use only keys issued to you, within each provider's terms.

## Examples

- [`examples/translate_batch.py`](examples/translate_batch.py) — batch
  headline translation spread across free tiers.

## Roadmap

- [ ] Streaming responses
- [ ] Per-provider reset timezones (some quotas reset on UTC, some local)
- [ ] Async API
- [ ] More presets (Cerebras, Mistral, GitHub Models)

## License

MIT
