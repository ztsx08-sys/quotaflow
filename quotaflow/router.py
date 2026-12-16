"""Core router: try providers in order, respect daily budgets, fail over."""
import json, os, time, urllib.request, urllib.error
from dataclasses import dataclass, field
from .ledger import Ledger
from .presets import PRESETS

RETRYABLE = {408, 409, 425, 429, 500, 502, 503, 504}

class AllProvidersExhausted(RuntimeError):
    def __init__(self, attempts):
        self.attempts = attempts
        super().__init__("all providers exhausted or unavailable: " +
                         "; ".join(f"{a['provider']}: {a['error']}" for a in attempts))

@dataclass
class Provider:
    name: str
    base_url: str
    model: str
    api_key: str = ""
    api_key_env: str = ""
    daily_requests: int = 0      # 0 = unlimited (local guard only)
    daily_tokens: int = 0
    daily_usd: float = 0.0
    priority: int = 0
    cooldown_until: float = field(default=0.0, repr=False)

    @classmethod
    def from_preset(cls, name, **overrides):
        if name not in PRESETS:
            raise KeyError(f"unknown preset {name!r}; known: {sorted(PRESETS)}")
        cfg = {k: v for k, v in PRESETS[name].items() if k != "note"}
        cfg.update(overrides)
        return cls(name=name, **cfg)

    def key(self):
        return self.api_key or os.environ.get(self.api_key_env, "")

@dataclass
class ChatResult:
    text: str
    provider: str
    model: str
    usage: dict
    attempts: list

class QuotaFlow:
    """Route chat completions across free-tier providers with daily budgets.

    Example:
        flow = QuotaFlow([Provider.from_preset("amd-token-factory"),
                          Provider.from_preset("gemini")])
        print(flow.chat("Hello").text)
    """
    def __init__(self, providers, ledger=None, timeout=120, transport=None):
        self.providers = sorted(providers, key=lambda p: p.priority)
        self.ledger = ledger or Ledger()
        self.timeout = timeout
        self._transport = transport or self._http

    # -- budget guard -----------------------------------------------------
    def _budget_left(self, p):
        used = self.ledger.today(p.name)
        if p.daily_requests and used["requests"] >= p.daily_requests:
            return False
        if p.daily_tokens and used["tokens"] >= p.daily_tokens:
            return False
        if p.daily_usd and used["usd"] >= p.daily_usd:
            return False
        return True

    # -- transport ---------------------------------------------------------
    def _http(self, provider, payload):
        req = urllib.request.Request(
            provider.base_url.rstrip("/") + "/chat/completions",
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json",
                     "Authorization": f"Bearer {provider.key()}"})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                return r.status, json.loads(r.read().decode("utf-8", "ignore"))
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "ignore")
            try:
                return e.code, json.loads(body)
            except Exception:
                return e.code, {"error": body[:300]}

    # -- main entry ---------------------------------------------------------
    def chat(self, prompt, system=None, model=None, max_tokens=2000, **kw):
        messages = ([{"role": "system", "content": system}] if system else []) + \
                   [{"role": "user", "content": prompt}]
        attempts = []
        for p in self.providers:
            if not p.key():
                attempts.append({"provider": p.name, "error": "no api key"})
                continue
            if time.time() < p.cooldown_until:
                attempts.append({"provider": p.name, "error": "cooling down"})
                continue
            if not self._budget_left(p):
                attempts.append({"provider": p.name, "error": "daily budget reached"})
                continue
            payload = {"model": model or p.model, "messages": messages,
                       "max_tokens": max_tokens, **kw}
            try:
                status, body = self._transport(p, payload)
            except Exception as e:  # network error -> fail over
                self.ledger.record(p.name, error=True)
                attempts.append({"provider": p.name, "error": repr(e)[:160]})
                continue
            if status == 200 and body.get("choices"):
                usage = body.get("usage") or {}
                cost = usage.get("cost") or 0.0
                self.ledger.record(p.name, tokens=usage.get("total_tokens", 0), usd=cost)
                return ChatResult(
                    text=body["choices"][0]["message"]["content"],
                    provider=p.name, model=payload["model"],
                    usage=usage, attempts=attempts)
            self.ledger.record(p.name, error=True)
            err = str((body.get("error") or {}).get("message") or body)[:160]
            attempts.append({"provider": p.name, "error": f"HTTP {status} {err}"})
            if status == 429:
                p.cooldown_until = time.time() + 300  # back off 5 minutes
            if status not in RETRYABLE and status != 429:
                continue  # auth/config errors: still try the next provider
        raise AllProvidersExhausted(attempts)

    def usage(self):
        rows = []
        for p in self.providers:
            used = self.ledger.today(p.name)
            rows.append({"provider": p.name, "model": p.model, **used,
                         "daily_requests": p.daily_requests or None,
                         "daily_tokens": p.daily_tokens or None,
                         "daily_usd": p.daily_usd or None,
                         "has_key": bool(p.key())})
        return rows
