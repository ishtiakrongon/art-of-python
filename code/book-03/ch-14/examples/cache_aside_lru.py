"""Bounded TTL + LRU cache built on OrderedDict with injectable clock."""

from __future__ import annotations

import time
from collections import OrderedDict
from collections.abc import Callable


class TtlLruCache[K, V]:
    """O(1) bounded LRU cache with per-entry TTL expiration."""

    def __init__(
        self,
        max_size: int,
        ttl_s: float,
        *,
        clock: Callable[[], float] | None = None,
    ) -> None:
        if max_size < 1:
            raise ValueError("max_size must be at least 1.")
        if ttl_s <= 0:
            raise ValueError("ttl_s must be positive.")
        self._max_size = max_size
        self._ttl_s = ttl_s
        self._clock = clock or time.monotonic
        self._entries: OrderedDict[K, tuple[V, float]] = OrderedDict()

    def get(self, key: K) -> V | None:
        item = self._entries.get(key)
        if item is None:
            return None
        value, expires_at = item
        if self._clock() >= expires_at:
            del self._entries[key]
            return None
        self._entries.move_to_end(key)
        return value

    def set(self, key: K, value: V) -> None:
        expires_at = self._clock() + self._ttl_s
        self._entries[key] = (value, expires_at)
        self._entries.move_to_end(key)
        while len(self._entries) > self._max_size:
            self._entries.popitem(last=False)

    def invalidate(self, key: K) -> bool:
        return self._entries.pop(key, None) is not None


if __name__ == "__main__":
    now = [100.0]
    cache: TtlLruCache[str, int] = TtlLruCache(
        max_size=2, ttl_s=30.0, clock=lambda: now[0]
    )
    cache.set("room:301", 18_500)
    cache.set("room:302", 21_000)
    print("Hit room:301 (refreshes LRU):", cache.get("room:301"))
    cache.set("room:303", 25_000)  # Evicts least-recently-used room:302
    print("Evicted room:302:", cache.get("room:302"))
    now[0] += 30.0
    print("Expired room:301 after TTL:", cache.get("room:301"))
