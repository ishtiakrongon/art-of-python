"""Safe HTTP client retry loop with full jitter and Retry-After respect."""

from __future__ import annotations

import random
from collections.abc import Callable
from dataclasses import dataclass

RETRYABLE_STATUSES = frozenset({429, 502, 503, 504})


@dataclass(frozen=True)
class SimulatedReply:
    status: int
    body: dict[str, object]
    retry_after: float | None = None


def compute_backoff_seconds(
    attempt: int,
    *,
    base: float = 0.25,
    cap: float = 8.0,
    rng: random.Random,
    retry_after: float | None = None,
) -> float:
    """Compute Full Jitter delay or honor server Retry-After header."""
    if retry_after is not None and retry_after > 0:
        return min(retry_after, cap)
    ceiling = min(cap, base * (2**attempt))
    return rng.uniform(0.0, ceiling)


def call_with_retries(
    send: Callable[[], SimulatedReply],
    *,
    max_attempts: int = 4,
    sleep_fn: Callable[[float], None] = lambda _s: None,
    rng: random.Random | None = None,
) -> tuple[SimulatedReply, list[float]]:
    """Retry only transient statuses; never retry 400/409/422 errors."""
    local_rng = rng or random.Random(42)
    delays: list[float] = []
    for attempt in range(max_attempts):
        reply = send()
        if (
            reply.status not in RETRYABLE_STATUSES
            or attempt == max_attempts - 1
        ):
            return reply, delays
        delay = compute_backoff_seconds(
            attempt, rng=local_rng, retry_after=reply.retry_after
        )
        delays.append(round(delay, 3))
        sleep_fn(delay)
    raise AssertionError("Unreachable")


if __name__ == "__main__":
    replies = iter(
        [
            SimulatedReply(503, {"error": "overloaded"}),
            SimulatedReply(429, {"error": "rate_limited"}, retry_after=1.5),
            SimulatedReply(201, {"id": "bk-0001"}),
        ]
    )
    final, waits = call_with_retries(lambda: next(replies))
    print(f"Final status={final.status}, waits={waits}")
