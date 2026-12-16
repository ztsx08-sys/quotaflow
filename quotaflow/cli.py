"""quotaflow command line: ask / providers / usage."""
import argparse, json, os, sys
from .router import QuotaFlow, Provider, AllProvidersExhausted
from .presets import PRESETS

def build_flow(names):
    return QuotaFlow([Provider.from_preset(n.strip()) for n in names.split(",") if n.strip()])

def main(argv=None):
    ap = argparse.ArgumentParser(prog="quotaflow",
        description="Route prompts across free-tier LLM APIs with daily budgets.")
    ap.add_argument("--providers", default=os.environ.get(
        "QUOTAFLOW_PROVIDERS", "amd-token-factory,gemini,groq"),
        help="comma-separated preset names, tried in order")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("ask", help="send a prompt")
    a.add_argument("prompt")
    a.add_argument("--system")
    a.add_argument("--max-tokens", type=int, default=2000)
    sub.add_parser("providers", help="list built-in presets")
    sub.add_parser("usage", help="today's usage per provider")
    args = ap.parse_args(argv)

    if args.cmd == "providers":
        for name, cfg in PRESETS.items():
            print(f"{name:20s} {cfg['model']:28s} key=${cfg['api_key_env']}  {cfg.get('note','')}")
        return 0
    flow = build_flow(args.providers)
    if args.cmd == "usage":
        print(json.dumps(flow.usage(), indent=1, ensure_ascii=False))
        return 0
    try:
        r = flow.chat(args.prompt, system=args.system, max_tokens=args.max_tokens)
    except AllProvidersExhausted as e:
        print(str(e), file=sys.stderr)
        return 1
    print(r.text)
    print(f"\n[{r.provider} · {r.model} · {r.usage.get('total_tokens','?')} tokens]",
          file=sys.stderr)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
