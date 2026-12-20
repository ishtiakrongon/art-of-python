"""Milestone 2: Token Bucket rate limiter with exact Retry-After headers."""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class RateLimitDecision:
    allowed: bool
    limit: int
    remaining: int
    reset_seconds: int
    retry_after_seconds: int | None = None

    def to_headers(self) -> list[tuple[str, str]]:
        headers = [
            ("RateLimit-Limit", str(self.limit)),
            ("RateLimit-Remaining", str(self.remaining)),
            ("RateLimit-Reset", str(self.reset_seconds)),
        ]
        if not self.allowed and self.retry_after_seconds is not None:
            headers.append(("Retry-After", str(self.retry_after_seconds)))
        return headers


class TokenBucketLimiter:
    """O(1)-memory per-client Token Bucket limiter with injectable clock."""

    def __init__(
        self,
        *,
        capacity: int,
        refill_per_sec: float,
        clock: Callable[[], float],
    ) -> None:
        if capacity < 1 or refill_per_sec <= 0:
            raise ValueError("capacity >= 1 and refill_per_sec > 0 required.")
        self._capacity = float(capacity)
        self._rate = refill_per_sec
        self._clock = clock
        self._buckets: dict[str, tuple[float, float]] = {}

    def consume(self, client_id: str, cost: float = 1.0) -> RateLimitDecision:
        now = self._clock()
        tokens, last_ts = self._buckets.get(client_id, (self._capacity, now))
        elapsed = max(0.0, now - last_ts)
        tokens = min(self._capacity, tokens + elapsed * self._rate)

        if tokens < cost:
            deficit = cost - tokens
            wait_sec = max(1, math.ceil(deficit / self._rate))
            self._buckets[client_id] = (tokens, now)
            return RateLimitDecision(
                allowed=False,
                limit=int(self._capacity),
                remaining=0,
                reset_seconds=wait_sec,
                retry_after_seconds=wait_sec,
            )

        remaining_tokens = tokens - cost
        self._buckets[client_id] = (remaining_tokens, now)
        full_refill = math.ceil(
            (self._capacity - remaining_tokens) / self._rate
        )
        return RateLimitDecision(
            allowed=True,
            limit=int(self._capacity),
            remaining=int(math.floor(remaining_tokens)),
            reset_seconds=full_refill,
        )
