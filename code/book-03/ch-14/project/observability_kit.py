"""Complete Chapter 14 Reference: Cache-Aside, Config, Telemetry & Probes."""

from __future__ import annotations

import json
import sqlite3
import time
from collections import OrderedDict, defaultdict
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field

VALID_LOG_LEVELS = frozenset({"DEBUG", "INFO", "WARNING", "ERROR"})
SENSITIVE_KEYS = frozenset(
    {
        "password",
        "secret",
        "signing_secret",
        "token",
        "authorization",
        "api_key",
    }
)


@dataclass(frozen=True)
class AppConfig:
    """Immutable 12-factor typed configuration with secret redaction."""

    env: str
    db_path: str
    cache_max_size: int
    cache_ttl_s: float
    log_level: str
    signing_secret: str = field(repr=False)

    def safe_dict(self) -> dict[str, object]:
        return {
            "env": self.env,
            "db_path": self.db_path,
            "cache_max_size": self.cache_max_size,
            "cache_ttl_s": self.cache_ttl_s,
            "log_level": self.log_level,
            "signing_secret": "***REDACTED***",
        }

    def __repr__(self) -> str:
        return (
            f"AppConfig(env={self.env!r}, db_path={self.db_path!r}, "
            f"cache_max_size={self.cache_max_size}, "
            f"cache_ttl_s={self.cache_ttl_s}, "
            f"log_level={self.log_level!r}, "
            "signing_secret='***REDACTED***')"
        )

    @classmethod
    def from_env(cls, environ: Mapping[str, str]) -> AppConfig:
        env = environ.get("OPS_ENV", "development").strip().lower()
        if env not in {"development", "staging", "production"}:
            raise ValueError(f"Invalid OPS_ENV: '{env}'.")
        secret = environ.get("OPS_SIGNING_SECRET", "")
        if len(secret) < 16:
            raise ValueError(
                "OPS_SIGNING_SECRET must be at least 16 characters."
            )
        cache_max = int(environ.get("OPS_CACHE_MAX_SIZE", "64"))
        cache_ttl = float(environ.get("OPS_CACHE_TTL_S", "30.0"))
        if cache_max < 1 or cache_ttl <= 0:
            raise ValueError("Cache size and TTL must be positive.")
        log_level = environ.get("OPS_LOG_LEVEL", "INFO").strip().upper()
        if log_level not in VALID_LOG_LEVELS:
            raise ValueError(f"Invalid OPS_LOG_LEVEL: '{log_level}'.")
        return cls(
            env=env,
            db_path=environ.get("OPS_DB_PATH", ":memory:"),
            cache_max_size=cache_max,
            cache_ttl_s=cache_ttl,
            log_level=log_level,
            signing_secret=secret,
        )


@dataclass(frozen=True)
class CacheStats:
    hits: int
    misses: int
    evictions: int
    invalidations: int
    size: int


class TtlLruCache[K, V]:
    """O(1) bounded TTL + LRU cache backed by OrderedDict."""

    def __init__(
        self,
        max_size: int,
        ttl_s: float,
        *,
        clock: Callable[[], float] | None = None,
    ) -> None:
        if max_size < 1 or ttl_s <= 0:
            raise ValueError("max_size >= 1 and ttl_s > 0 required.")
        self._max_size = max_size
        self._ttl_s = ttl_s
        self._clock = clock or time.monotonic
        self._store: OrderedDict[K, tuple[V, float]] = OrderedDict()
        self._hits = 0
        self._misses = 0
        self._evictions = 0
        self._invalidations = 0

    def get(self, key: K) -> V | None:
        entry = self._store.get(key)
        if entry is None:
            self._misses += 1
            return None
        value, expires_at = entry
        if self._clock() >= expires_at:
            del self._store[key]
            self._misses += 1
            return None
        self._store.move_to_end(key)
        self._hits += 1
        return value

    def set(self, key: K, value: V) -> None:
        self._store[key] = (value, self._clock() + self._ttl_s)
        self._store.move_to_end(key)
        while len(self._store) > self._max_size:
            self._store.popitem(last=False)
            self._evictions += 1

    def invalidate(self, key: K) -> bool:
        if self._store.pop(key, None) is not None:
            self._invalidations += 1
            return True
        return False

    def stats(self) -> CacheStats:
        return CacheStats(
            hits=self._hits,
            misses=self._misses,
            evictions=self._evictions,
            invalidations=self._invalidations,
            size=len(self._store),
        )


class JsonLogSink:
    """Emit structured JSON log lines with request correlation & redaction."""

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
            safe[key] = (
                "***REDACTED***" if key.lower() in SENSITIVE_KEYS else value
            )
        record = {
            "level": level.upper(),
            "event": event,
            "request_id": request_id,
            **safe,
        }
        line = json.dumps(record, sort_keys=True, separators=(",", ":"))
        self.lines.append(line)
        return line


class MetricsRegistry:
    """Track request/cache counters and latency histograms in memory."""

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
        return ProbeResult(status_code=200, ok=True, detail="alive")

    def readiness(self, conn: sqlite3.Connection) -> ProbeResult:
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


class InstrumentedRoomService:
    """Cache-aside room service emitting structured JSON logs and metrics."""

    def __init__(
        self,
        conn: sqlite3.Connection,
        config: AppConfig,
        *,
        clock: Callable[[], float] | None = None,
    ) -> None:
        self._conn = conn
        self._clock = clock or time.monotonic
        self.cache: TtlLruCache[str, dict[str, object]] = TtlLruCache(
            config.cache_max_size, config.cache_ttl_s, clock=self._clock
        )
        self.logs = JsonLogSink()
        self.metrics = MetricsRegistry()
        self.health = HealthProbe()

        self._conn.execute(
            "CREATE TABLE IF NOT EXISTS rooms ("
            "room_id TEXT PRIMARY KEY, "
            "name TEXT NOT NULL, "
            "rate_yen INTEGER NOT NULL)"
        )
        self._conn.commit()
        self.logs.emit(
            "info",
            "service.boot",
            request_id="boot",
            **config.safe_dict(),
        )

    def upsert_room(
        self,
        room_id: str,
        name: str,
        rate_yen: int,
        *,
        request_id: str,
    ) -> None:
        started = time.perf_counter()
        self._conn.execute(
            "INSERT INTO rooms (room_id, name, rate_yen) VALUES (?, ?, ?) "
            "ON CONFLICT(room_id) DO UPDATE SET name=excluded.name, "
            "rate_yen=excluded.rate_yen",
            (room_id, name, rate_yen),
        )
        self._conn.commit()
        invalidated = self.cache.invalidate(room_id)
        self.metrics.inc("room_writes_total")
        if invalidated:
            self.metrics.inc("cache_invalidations_total")
        self.metrics.observe_ms(
            "room_write_ms", (time.perf_counter() - started) * 1000
        )
        self.logs.emit(
            "info",
            "room.upserted",
            request_id=request_id,
            room_id=room_id,
            rate_yen=rate_yen,
            cache_invalidated=invalidated,
        )

    def get_room(
        self, room_id: str, *, request_id: str
    ) -> dict[str, object] | None:
        started = time.perf_counter()
        cached = self.cache.get(room_id)
        if cached is not None:
            self.metrics.inc("cache_hits_total")
            self.metrics.observe_ms(
                "room_read_ms", (time.perf_counter() - started) * 1000
            )
            self.logs.emit(
                "info",
                "room.fetched",
                request_id=request_id,
                room_id=room_id,
                source="cache",
            )
            return dict(cached)

        self.metrics.inc("cache_misses_total")
        row = self._conn.execute(
            "SELECT room_id, name, rate_yen FROM rooms WHERE room_id = ?",
            (room_id,),
        ).fetchone()
        if row is None:
            self.logs.emit(
                "warning",
                "room.not_found",
                request_id=request_id,
                room_id=room_id,
            )
            return None

        room = {
            "room_id": str(row[0]),
            "name": str(row[1]),
            "rate_yen": int(row[2]),
        }
        self.cache.set(room_id, room)
        self.metrics.observe_ms(
            "room_read_ms", (time.perf_counter() - started) * 1000
        )
        self.logs.emit(
            "info",
            "room.fetched",
            request_id=request_id,
            room_id=room_id,
            source="sqlite",
        )
        return dict(room)


def run_demo() -> None:
    cfg = AppConfig.from_env(
        {
            "OPS_ENV": "production",
            "OPS_CACHE_MAX_SIZE": "4",
            "OPS_CACHE_TTL_S": "30",
            "OPS_SIGNING_SECRET": "hotel-ops-prod-signing-secret-2026",
        }
    )
    now = [1000.0]
    conn = sqlite3.connect(cfg.db_path)
    try:
        svc = InstrumentedRoomService(conn, cfg, clock=lambda: now[0])
        svc.upsert_room("301", "Kyoto Twin", 18_500, request_id="req-01")
        first = svc.get_room("301", request_id="req-02")
        second = svc.get_room("301", request_id="req-03")
        svc.upsert_room("301", "Kyoto Twin", 21_000, request_id="req-04")
        third = svc.get_room("301", request_id="req-05")

        print("Config:", repr(cfg))
        print("Read 1 (DB):", first)
        print("Read 2 (Cache):", second)
        print("Read 3 (Post-Invalidation):", third)
        print("Cache stats:", svc.cache.stats())
        print("Counters:", svc.metrics.snapshot()["counters"])
        print("Healthz:", svc.health.liveness())
        print("Readyz:", svc.health.readiness(conn))
        print("Last JSON log:", svc.logs.lines[-1])
    finally:
        conn.close()


if __name__ == "__main__":
    run_demo()
