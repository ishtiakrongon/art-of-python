"""Resilience & telemetry primitives: Token Bucket, TTL+LRU, JSON Logs."""

from __future__ import annotations

import json
import math
import time
from collections import OrderedDict, defaultdict
from collections.abc import Callable

SENSITIVE_KEYS = frozenset(
    {
        "password",
        "secret",
        "signing_secret",
        "token",
        "authorization",
    }
)


class TokenBucketLimiter:
    """Per-client Token Bucket rate limiter with injectable clock."""

    def __init__(
        self,
        capacity: int,
        refill_per_s: float,
        *,
        clock: Callable[[], float] | None = None,
    ) -> None:
        self._capacity = float(capacity)
        self._refill_per_s = refill_per_s
        self._clock = clock or time.monotonic
        self._buckets: dict[str, tuple[float, float]] = {}

    def allow(self, client_key: str) -> tuple[bool, int]:
        """Return (allowed, retry_after_seconds)."""
        now = self._clock()
        tokens, last_ts = self._buckets.get(client_key, (self._capacity, now))
        elapsed = max(0.0, now - last_ts)
        tokens = min(self._capacity, tokens + elapsed * self._refill_per_s)
        if tokens >= 1.0:
            self._buckets[client_key] = (tokens - 1.0, now)
            return True, 0
        self._buckets[client_key] = (tokens, now)
        wait_s = (1.0 - tokens) / self._refill_per_s
        return False, max(1, math.ceil(wait_s))


class TtlLruCache[K, V]:
    """O(1) bounded LRU cache with per-entry TTL expiration."""

    def __init__(
        self,
        max_size: int,
        ttl_s: float,
        *,
        clock: Callable[[], float] | None = None,
    ) -> None:
        self._max_size = max_size
        self._ttl_s = ttl_s
        self._clock = clock or time.monotonic
        self._store: OrderedDict[K, tuple[V, float]] = OrderedDict()

    def get(self, key: K) -> V | None:
        entry = self._store.get(key)
        if entry is None:
            return None
        value, expires_at = entry
        if self._clock() >= expires_at:
            del self._store[key]
            return None
        self._store.move_to_end(key)
        return value

    def set(self, key: K, value: V) -> None:
        self._store[key] = (value, self._clock() + self._ttl_s)
        self._store.move_to_end(key)
        while len(self._store) > self._max_size:
            self._store.popitem(last=False)

    def invalidate(self, key: K) -> bool:
        return self._store.pop(key, None) is not None


class JsonLogSink:
    """Structured single-line JSON log sink with correlation & redaction."""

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
        safe = {
            k: ("***REDACTED***" if k.lower() in SENSITIVE_KEYS else v)
            for k, v in fields.items()
        }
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

    BUCKETS_MS = (5.0, 25.0, 100.0, float("inf"))

    def __init__(self) -> None:
        self._counters: dict[str, int] = defaultdict(int)
        self._histograms: dict[str, dict[str, int]] = {}

    def inc(self, name: str, delta: int = 1) -> None:
        self._counters[name] += delta

    def observe_ms(self, name: str, elapsed_ms: float) -> None:
        buckets = self._histograms.setdefault(
            name,
            {
                f"le_{b}ms" if b != float("inf") else "le_inf": 0
                for b in self.BUCKETS_MS
            },
        )
        for bound in self.BUCKETS_MS:
            if elapsed_ms <= bound:
                key = f"le_{bound}ms" if bound != float("inf") else "le_inf"
                buckets[key] += 1

    def snapshot(self) -> dict[str, object]:
        return {
            "counters": dict(self._counters),
            "histograms": {k: dict(v) for k, v in self._histograms.items()},
        }
