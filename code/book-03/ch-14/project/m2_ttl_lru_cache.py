"""Milestone 2: Bounded TTL + LRU cache with SQLite cache-aside service."""

from __future__ import annotations

import sqlite3
import time
from collections import OrderedDict
from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class CacheStats:
    hits: int
    misses: int
    evictions: int
    invalidations: int
    size: int


class TtlLruCache[K, V]:
    """Bounded LRU cache with per-entry TTL and observability counters."""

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


class RoomCatalogService:
    """Cache-aside reader/writer backed by SQLite with write invalidation."""

    def __init__(
        self,
        conn: sqlite3.Connection,
        cache: TtlLruCache[str, dict[str, object]],
    ) -> None:
        self._conn = conn
        self._cache = cache
        self._conn.execute(
            "CREATE TABLE IF NOT EXISTS rooms ("
            "room_id TEXT PRIMARY KEY, "
            "name TEXT NOT NULL, "
            "rate_yen INTEGER NOT NULL)"
        )
        self._conn.commit()

    def upsert_room(self, room_id: str, name: str, rate_yen: int) -> None:
        self._conn.execute(
            "INSERT INTO rooms (room_id, name, rate_yen) VALUES (?, ?, ?) "
            "ON CONFLICT(room_id) DO UPDATE SET name=excluded.name, "
            "rate_yen=excluded.rate_yen",
            (room_id, name, rate_yen),
        )
        self._conn.commit()
        # Invalidate strictly AFTER SQLite commit succeeds!
        self._cache.invalidate(room_id)

    def get_room(self, room_id: str) -> dict[str, object] | None:
        cached = self._cache.get(room_id)
        if cached is not None:
            return dict(cached)
        row = self._conn.execute(
            "SELECT room_id, name, rate_yen FROM rooms WHERE room_id = ?",
            (room_id,),
        ).fetchone()
        if row is None:
            return None
        room = {
            "room_id": str(row[0]),
            "name": str(row[1]),
            "rate_yen": int(row[2]),
        }
        self._cache.set(room_id, room)
        return dict(room)
