"""Tiny JSON ledger tracking per-provider daily usage."""
import json, os, threading
from datetime import date
from pathlib import Path

class Ledger:
    def __init__(self, path=None):
        self.path = Path(path or os.environ.get("QUOTAFLOW_LEDGER", "~/.quotaflow/ledger.json")).expanduser()
        self._lock = threading.Lock()
        self._data = self._load()

    def _load(self):
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except Exception:
            return {}

    def _save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self._data, indent=1), encoding="utf-8")
        tmp.replace(self.path)

    def today(self, provider):
        return self._data.get(date.today().isoformat(), {}).get(
            provider, {"requests": 0, "tokens": 0, "usd": 0.0, "errors": 0})

    def record(self, provider, tokens=0, usd=0.0, error=False):
        with self._lock:
            day = self._data.setdefault(date.today().isoformat(), {})
            row = day.setdefault(provider, {"requests": 0, "tokens": 0, "usd": 0.0, "errors": 0})
            row["requests"] += 1
            row["tokens"] += int(tokens or 0)
            row["usd"] = round(row["usd"] + float(usd or 0.0), 6)
            if error:
                row["errors"] += 1
            self._save()
            return dict(row)

    def report(self):
        return {p: self.today(p) for p in self._data.get(date.today().isoformat(), {})}
