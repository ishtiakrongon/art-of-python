"""Milestone 1: TTL-aware IdempotencyStore with SHA-256 mismatch guard."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any


class IdempotencyConflictError(Exception):
    """Raised when an Idempotency-Key is reused with a different payload."""


@dataclass(frozen=True)
class CachedOutcome:
    request_sha256: str
    status: int
    body: dict[str, Any]
    expires_at: float


def compute_request_hash(
    method: str, path: str, payload: dict[str, Any]
) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    raw = f"{method.upper()}:{path}:{canonical}".encode()
    return hashlib.sha256(raw).hexdigest()


class IdempotencyStore:
    """Stores key -> (request_sha256, status, body) with TTL expiration."""

    def __init__(
        self,
        *,
        ttl_seconds: float = 86400.0,
        clock: Callable[[], float] = lambda: 0.0,
    ) -> None:
        self._ttl = ttl_seconds
        self._clock = clock
        self._records: dict[str, CachedOutcome] = {}

    def lookup(self, key: str, request_sha256: str) -> CachedOutcome | None:
        """Return cached outcome on match, or raise on payload mismatch."""
        now = self._clock()
        record = self._records.get(key)
        if record is None:
            return None
        if now >= record.expires_at:
            del self._records[key]
            return None
        if record.request_sha256 != request_sha256:
            raise IdempotencyConflictError(
                f"Idempotency-Key '{key}' was already used with a different "
                "request payload."
            )
        return record

    def save(
        self,
        key: str,
        request_sha256: str,
        *,
        status: int,
        body: dict[str, Any],
    ) -> CachedOutcome:
        outcome = CachedOutcome(
            request_sha256=request_sha256,
            status=status,
            body=dict(body),
            expires_at=self._clock() + self._ttl,
        )
        self._records[key] = outcome
        return outcome


if __name__ == "__main__":
    store = IdempotencyStore(ttl_seconds=3600.0, clock=lambda: 100.0)
    h1 = compute_request_hash("POST", "/bookings", {"room_id": "rm-301"})
    store.save("key-1", h1, status=201, body={"id": "bk-0001"})
    print("Replay lookup:", store.lookup("key-1", h1))
