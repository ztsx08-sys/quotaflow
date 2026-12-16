import sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from quotaflow import QuotaFlow, Provider, AllProvidersExhausted
from quotaflow.ledger import Ledger

def flow(transport, **kw):
    ledger = Ledger(Path(tempfile.mkdtemp()) / "ledger.json")
    providers = [
        Provider("a", "https://a.example/v1", "m-a", api_key="k1", **kw),
        Provider("b", "https://b.example/v1", "m-b", api_key="k2"),
    ]
    return QuotaFlow(providers, ledger=ledger, transport=transport)

def ok(provider, payload):
    return 200, {"choices": [{"message": {"content": f"hi from {provider.name}"}}],
                 "usage": {"total_tokens": 12, "cost": 0.001}}

def test_first_provider_answers():
    r = flow(ok).chat("hello")
    assert r.provider == "a" and r.text == "hi from a"

def test_failover_on_429():
    def t(provider, payload):
        if provider.name == "a":
            return 429, {"error": {"message": "rate limited"}}
        return ok(provider, payload)
    r = flow(t).chat("hello")
    assert r.provider == "b"
    assert r.attempts[0]["provider"] == "a"

def test_failover_on_network_error():
    def t(provider, payload):
        if provider.name == "a":
            raise TimeoutError("slow")
        return ok(provider, payload)
    assert flow(t).chat("hello").provider == "b"

def test_daily_request_budget_skips_provider():
    f = flow(ok, daily_requests=1)
    assert f.chat("one").provider == "a"
    assert f.chat("two").provider == "b"  # a exhausted for today

def test_all_exhausted_raises_with_attempts():
    def t(provider, payload):
        return 503, {"error": {"message": "down"}}
    try:
        flow(t).chat("hello")
        raise AssertionError("should have raised")
    except AllProvidersExhausted as e:
        assert len(e.attempts) == 2

def test_usage_report():
    f = flow(ok)
    f.chat("hello")
    rows = {r["provider"]: r for r in f.usage()}
    assert rows["a"]["requests"] == 1 and rows["a"]["tokens"] == 12
