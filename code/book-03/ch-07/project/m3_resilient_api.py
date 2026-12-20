"""Milestone 3: Rate Limiter + Idempotency Guard on POST /bookings."""

from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class GuardResponse:
    status: int
    body: dict[str, Any]
    headers: tuple[tuple[str, str], ...] = ()


class ResilientBookingService:
    """Evaluates rate limit FIRST, then Idempotency-Key replay / conflict."""

    def __init__(
        self,
        *,
        capacity: int = 3,
        refill_per_sec: float = 0.5,
        ttl_seconds: float = 3600.0,
        clock: Callable[[], float],
    ) -> None:
        self._capacity = float(capacity)
        self._rate = refill_per_sec
        self._ttl = ttl_seconds
        self._clock = clock
        self._buckets: dict[str, tuple[float, float]] = {}
        self._idem: dict[str, tuple[str, int, dict[str, Any], float]] = {}
        self._bookings: list[dict[str, Any]] = []

    def create_booking(
        self,
        *,
        client_id: str,
        idempotency_key: str | None,
        payload: dict[str, Any],
    ) -> GuardResponse:
        # 1. Rate-limit FIRST so floods never exhaust idempotency storage
        allowed, rl_headers = self._take_token(client_id)
        if not allowed:
            return GuardResponse(
                status=429,
                body={
                    "error": "Too Many Requests",
                    "detail": "Rate limit exceeded. Retry after Retry-After.",
                },
                headers=tuple(rl_headers),
            )

        if not idempotency_key or not idempotency_key.strip():
            return GuardResponse(
                status=400,
                body={"error": "Missing required Idempotency-Key header."},
                headers=tuple(rl_headers),
            )

        key = f"{client_id}:{idempotency_key.strip()}"
        req_hash = self._fingerprint(payload)
        now = self._clock()

        existing = self._idem.get(key)
        if existing is not None:
            saved_hash, saved_status, saved_body, expires_at = existing
            if now < expires_at:
                if saved_hash != req_hash:
                    return GuardResponse(
                        status=409,
                        body={
                            "error": "Idempotency-Key reused with different "
                            "payload."
                        },
                        headers=tuple(rl_headers),
                    )
                return GuardResponse(
                    status=saved_status,
                    body=dict(saved_body),
                    headers=(*rl_headers, ("Idempotency-Replayed", "true")),
                )
            del self._idem[key]

        booking_id = f"bk-{len(self._bookings) + 1:04d}"
        booking = {
            "id": booking_id,
            "room_id": str(payload["room_id"]),
            "guest_name": str(payload["guest_name"]),
            "nights": int(payload["nights"]),
            "total_yen": int(payload["nights"]) * 14000,
        }
        self._bookings.append(booking)
        self._idem[key] = (req_hash, 201, booking, now + self._ttl)
        return GuardResponse(
            status=201,
            body=booking,
            headers=(
                *rl_headers,
                ("Location", f"/bookings/{booking_id}"),
                ("Idempotency-Replayed", "false"),
            ),
        )

    def _fingerprint(self, payload: dict[str, Any]) -> str:
        raw = json.dumps(
            payload, sort_keys=True, separators=(",", ":")
        ).encode()
        return hashlib.sha256(raw).hexdigest()

    def _take_token(
        self, client_id: str
    ) -> tuple[bool, list[tuple[str, str]]]:
        now = self._clock()
        tokens, last_ts = self._buckets.get(client_id, (self._capacity, now))
        tokens = min(
            self._capacity, tokens + max(0.0, now - last_ts) * self._rate
        )
        if tokens < 1.0:
            wait = max(1, math.ceil((1.0 - tokens) / self._rate))
            self._buckets[client_id] = (tokens, now)
            return False, [
                ("RateLimit-Limit", str(int(self._capacity))),
                ("RateLimit-Remaining", "0"),
                ("RateLimit-Reset", str(wait)),
                ("Retry-After", str(wait)),
            ]
        rem = tokens - 1.0
        self._buckets[client_id] = (rem, now)
        reset = math.ceil((self._capacity - rem) / self._rate)
        return True, [
            ("RateLimit-Limit", str(int(self._capacity))),
            ("RateLimit-Remaining", str(int(math.floor(rem)))),
            ("RateLimit-Reset", str(reset)),
        ]
