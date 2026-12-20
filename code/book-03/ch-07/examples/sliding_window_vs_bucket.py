"""Compare O(1) Token Bucket vs exact Sliding Window Log rate limiters."""

from __future__ import annotations

from collections import deque
from collections.abc import Callable


class SlidingWindowLogLimiter:
    """Exact window limiter storing timestamps in a deque: O(N) memory."""

    def __init__(
        self,
        *,
        max_requests: int,
        window_seconds: float,
        clock: Callable[[], float],
    ) -> None:
        self._max = max_requests
        self._window = window_seconds
        self._clock = clock
        self._hits: dict[str, deque[float]] = {}

    def allow(self, client_id: str) -> bool:
        now = self._clock()
        bucket = self._hits.setdefault(client_id, deque())
        cutoff = now - self._window
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()
        if len(bucket) >= self._max:
            return False
        bucket.append(now)
        return True


class SimpleTokenBucket:
    """Smooth refill + controlled burst limiter in O(1) memory per client."""

    def __init__(
        self,
        *,
        capacity: float,
        refill_per_sec: float,
        clock: Callable[[], float],
    ) -> None:
        self._capacity = capacity
        self._rate = refill_per_sec
        self._clock = clock
        self._state: dict[str, tuple[float, float]] = {}

    def allow(self, client_id: str) -> bool:
        now = self._clock()
        tokens, last_ts = self._state.get(client_id, (self._capacity, now))
        elapsed = max(0.0, now - last_ts)
        tokens = min(self._capacity, tokens + elapsed * self._rate)
        if tokens < 1.0:
            self._state[client_id] = (tokens, now)
            return False
        self._state[client_id] = (tokens - 1.0, now)
        return True


if __name__ == "__main__":
    t = 0.0
    sw = SlidingWindowLogLimiter(
        max_requests=2, window_seconds=10.0, clock=lambda: t
    )
    tb = SimpleTokenBucket(capacity=2.0, refill_per_sec=0.2, clock=lambda: t)
    print("At t=0 (3 burst calls):", [sw.allow("c1") for _ in range(3)])
    t = 5.0
    print("At t=5s TokenBucket refilled 1 token:", tb.allow("c1"))
