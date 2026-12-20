"""Structured JSON logs with X-Request-ID, metrics, and health probes."""

from __future__ import annotations

import json
import sqlite3
from collections import defaultdict

REDACTED_KEYS = frozenset(
    {"password", "secret", "token", "authorization", "signing_secret"}
)


def format_json_log(
    level: str,
    event: str,
    *,
    request_id: str,
    fields: dict[str, object] | None = None,
) -> str:
    """Emit a single-line JSON log record with automatic secret redaction."""
    safe_fields: dict[str, object] = {}
    for key, value in (fields or {}).items():
        if key.lower() in REDACTED_KEYS:
            safe_fields[key] = "***REDACTED***"
        else:
            safe_fields[key] = value
    record = {
        "level": level.upper(),
        "event": event,
        "request_id": request_id,
        **safe_fields,
    }
    return json.dumps(record, sort_keys=True, separators=(",", ":"))


class SimpleMetrics:
    """Track request counters and latency histogram buckets in memory."""

    BUCKETS_MS = (5.0, 20.0, 100.0, float("inf"))

    def __init__(self) -> None:
        self.counters: dict[str, int] = defaultdict(int)
        self.latency_buckets: dict[str, int] = {
            f"le_{b}ms" if b != float("inf") else "le_inf": 0
            for b in self.BUCKETS_MS
        }

    def inc(self, name: str, delta: int = 1) -> None:
        self.counters[name] += delta

    def observe_latency_ms(self, duration_ms: float) -> None:
        for bound in self.BUCKETS_MS:
            if duration_ms <= bound:
                label = f"le_{bound}ms" if bound != float("inf") else "le_inf"
                self.latency_buckets[label] += 1


def check_readiness(conn: sqlite3.Connection) -> bool:
    """Return True only when the SQLite dependency answers SELECT 1."""
    try:
        row = conn.execute("SELECT 1").fetchone()
        return row is not None and row[0] == 1
    except sqlite3.Error:
        return False


if __name__ == "__main__":
    line = format_json_log(
        "info",
        "room.fetch",
        request_id="req-991a",
        fields={"room_id": "301", "cache_hit": True, "token": "eyJ-secret"},
    )
    print(line)
    metrics = SimpleMetrics()
    metrics.inc("http_requests_total")
    metrics.observe_latency_ms(4.2)
    print("Counters:", dict(metrics.counters))
    print("Latency buckets:", metrics.latency_buckets)
