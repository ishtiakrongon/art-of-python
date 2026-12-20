"""Milestone 3: Structured JSON logging, metrics registry & health probes."""

from __future__ import annotations

import json
import sqlite3
from collections import defaultdict
from dataclasses import dataclass

SENSITIVE_FIELD_NAMES = frozenset(
    {
        "password",
        "secret",
        "signing_secret",
        "token",
        "authorization",
        "api_key",
    }
)


class JsonLogSink:
    """Collect single-line JSON logs with correlation IDs and redaction."""

    def __init__(self) -> None:
        self.lines: list[str] = []

    def emit(
        self,
        level: str,
        event: str,
        *,
        request_id: str,
        **fields: object,
    ) -> str:
        safe: dict[str, object] = {}
        for key, value in fields.items():
            if key.lower() in SENSITIVE_FIELD_NAMES:
                safe[key] = "***REDACTED***"
            else:
                safe[key] = value
        payload = {
            "level": level.upper(),
            "event": event,
            "request_id": request_id,
            **safe,
        }
        line = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        self.lines.append(line)
        return line


class MetricsRegistry:
    """In-memory counters and cumulative latency histogram buckets."""

    BUCKET_BOUNDS_MS = (5.0, 20.0, 50.0, 200.0, float("inf"))

    def __init__(self) -> None:
        self._counters: dict[str, int] = defaultdict(int)
        self._histograms: dict[str, dict[str, int]] = {}

    def inc(self, metric_name: str, delta: int = 1) -> None:
        self._counters[metric_name] += delta

    def observe_ms(self, metric_name: str, elapsed_ms: float) -> None:
        buckets = self._histograms.setdefault(
            metric_name,
            {
                f"le_{b}ms" if b != float("inf") else "le_inf": 0
                for b in self.BUCKET_BOUNDS_MS
            },
        )
        for bound in self.BUCKET_BOUNDS_MS:
            if elapsed_ms <= bound:
                key = f"le_{bound}ms" if bound != float("inf") else "le_inf"
                buckets[key] += 1

    def snapshot(self) -> dict[str, object]:
        return {
            "counters": dict(self._counters),
            "histograms": {k: dict(v) for k, v in self._histograms.items()},
        }


@dataclass(frozen=True)
class ProbeResult:
    status_code: int
    ok: bool
    detail: str


class HealthProbe:
    """Separate process liveness (/healthz) from DB readiness (/readyz)."""

    def liveness(self) -> ProbeResult:
        """Process is alive and event/request loop is responding."""
        return ProbeResult(status_code=200, ok=True, detail="alive")

    def readiness(self, conn: sqlite3.Connection) -> ProbeResult:
        """Database dependency is reachable and accepts queries."""
        try:
            row = conn.execute("SELECT 1").fetchone()
            if row is not None and row[0] == 1:
                return ProbeResult(status_code=200, ok=True, detail="ready")
        except sqlite3.Error as exc:
            return ProbeResult(
                status_code=503, ok=False, detail=f"db_error: {exc}"
            )
        return ProbeResult(
            status_code=503, ok=False, detail="db_check_failed"
        )
