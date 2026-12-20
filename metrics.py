from contextlib import contextmanager
from threading import Lock
from time import perf_counter
from uuid import uuid4

from config import price


def cost(usage):
    cached = usage.input_tokens_details.cached_tokens
    parts = [
        (usage.input_tokens - cached, "INPUT_RATE"),
        (cached, "CACHED_RATE"),
        (usage.output_tokens, "OUTPUT_RATE"),
    ]
    if any(count and price(key) is None for count, key in parts):
        return None
    return sum(count * (price(key) or 0) for count, key in parts) / 1_000_000


class Meter:
    def __init__(self):
        self.events = []
        self.lock = Lock()

    @contextmanager
    def track(self, agent, branch, kind):
        start = perf_counter()
        event = {
            "call_id": str(uuid4()),
            "agent": agent,
            "branch": branch,
            "kind": kind,
            "input_tokens": None,
            "output_tokens": None,
            "cost_usd": None,
            "status": "failed",
        }
        try:
            yield event
            event["status"] = "ok"
        finally:
            event["latency_ms"] = round((perf_counter() - start) * 1000, 3)
            with self.lock:
                self.events.append(event)

    def summary(self, elapsed):
        calls = [e for e in self.events if e["kind"] == "model"]

        def total(events, key):
            vals = [e[key] for e in events]
            return None if None in vals else sum(vals)

        i, o = total(calls, "input_tokens"), total(calls, "output_tokens")
        return {
            "wall_ms": round(elapsed * 1000, 3),
            "model_calls": len(calls),
            "searches": len(self.events) - len(calls),
            "input_tokens": i,
            "output_tokens": o,
            "total_tokens": None if None in (i, o) else i + o,
            "cost_usd": total(self.events, "cost_usd"),
            "events": self.events,
        }
