"""Complete Reference: Idempotent Booking Guard & Token-Bucket Limiter."""

from __future__ import annotations

import hashlib
import io
import json
import math
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from http import HTTPStatus
from typing import Any

PROBLEM_CONTENT_TYPE = "application/problem+json; charset=utf-8"
JSON_CONTENT_TYPE = "application/json; charset=utf-8"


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
    """O(1)-memory Token Bucket rate limiter with deterministic clock."""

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
            wait = max(1, math.ceil((cost - tokens) / self._rate))
            self._buckets[client_id] = (tokens, now)
            return RateLimitDecision(
                allowed=False,
                limit=int(self._capacity),
                remaining=0,
                reset_seconds=wait,
                retry_after_seconds=wait,
            )

        remaining_tokens = tokens - cost
        self._buckets[client_id] = (remaining_tokens, now)
        reset = math.ceil((self._capacity - remaining_tokens) / self._rate)
        return RateLimitDecision(
            allowed=True,
            limit=int(self._capacity),
            remaining=int(math.floor(remaining_tokens)),
            reset_seconds=reset,
        )


class IdempotencyConflictError(Exception):
    pass


@dataclass(frozen=True)
class CachedResponse:
    request_sha256: str
    status: int
    body: dict[str, Any]
    location: str | None
    expires_at: float


class IdempotencyStore:
    """Scoped (client_id, Idempotency-Key) store with SHA-256 verification."""

    def __init__(
        self, *, ttl_seconds: float, clock: Callable[[], float]
    ) -> None:
        self._ttl = ttl_seconds
        self._clock = clock
        self._records: dict[str, CachedResponse] = {}

    @staticmethod
    def fingerprint(method: str, path: str, payload: dict[str, Any]) -> str:
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(
            f"{method.upper()}:{path}:{canonical}".encode()
        ).hexdigest()

    def lookup(self, scoped_key: str, req_hash: str) -> CachedResponse | None:
        record = self._records.get(scoped_key)
        if record is None:
            return None
        if self._clock() >= record.expires_at:
            del self._records[scoped_key]
            return None
        if record.request_sha256 != req_hash:
            raise IdempotencyConflictError(
                "Idempotency-Key was previously used with a different body."
            )
        return record

    def save(
        self,
        scoped_key: str,
        req_hash: str,
        *,
        status: int,
        body: dict[str, Any],
        location: str | None,
    ) -> CachedResponse:
        rec = CachedResponse(
            request_sha256=req_hash,
            status=status,
            body=dict(body),
            location=location,
            expires_at=self._clock() + self._ttl,
        )
        self._records[scoped_key] = rec
        return rec


@dataclass(frozen=True)
class ApiReply:
    status: int
    body: dict[str, Any]
    content_type: str = JSON_CONTENT_TYPE
    headers: tuple[tuple[str, str], ...] = ()


class ResilientBookingApp:
    """WSGI booking service protected by Token Bucket + Idempotency-Key."""

    def __init__(
        self,
        *,
        capacity: int = 3,
        refill_per_sec: float = 0.5,
        ttl_seconds: float = 86400.0,
        clock: Callable[[], float],
    ) -> None:
        self._limiter = TokenBucketLimiter(
            capacity=capacity, refill_per_sec=refill_per_sec, clock=clock
        )
        self._idempotency = IdempotencyStore(
            ttl_seconds=ttl_seconds, clock=clock
        )
        self._bookings: list[dict[str, Any]] = []

    @property
    def booking_count(self) -> int:
        return len(self._bookings)

    def handle_post_booking(
        self,
        *,
        client_id: str,
        idempotency_key: str | None,
        payload: dict[str, Any],
    ) -> ApiReply:
        decision = self._limiter.consume(client_id)
        rl_headers = decision.to_headers()
        if not decision.allowed:
            return ApiReply(
                status=429,
                content_type=PROBLEM_CONTENT_TYPE,
                body={
                    "type": "https://api.sakurainn.example/problems/rate-limit",
                    "title": "Too Many Requests",
                    "status": 429,
                    "detail": (
                        "Rate limit exceeded. Wait for Retry-After seconds."
                    ),
                    "instance": "/bookings",
                },
                headers=tuple(rl_headers),
            )

        if not idempotency_key or not idempotency_key.strip():
            return ApiReply(
                status=400,
                content_type=PROBLEM_CONTENT_TYPE,
                body={
                    "type": (
                        "https://api.sakurainn.example/problems/"
                        "missing-idempotency-key"
                    ),
                    "title": "Missing Idempotency-Key",
                    "status": 400,
                    "detail": "POST /bookings requires an Idempotency-Key.",
                    "instance": "/bookings",
                },
                headers=tuple(rl_headers),
            )

        scoped_key = f"{client_id}:{idempotency_key.strip()}"
        req_hash = IdempotencyStore.fingerprint("POST", "/bookings", payload)

        try:
            cached = self._idempotency.lookup(scoped_key, req_hash)
        except IdempotencyConflictError as exc:
            return ApiReply(
                status=409,
                content_type=PROBLEM_CONTENT_TYPE,
                body={
                    "type": (
                        "https://api.sakurainn.example/problems/"
                        "idempotency-conflict"
                    ),
                    "title": "Idempotency Key Conflict",
                    "status": 409,
                    "detail": str(exc),
                    "instance": "/bookings",
                },
                headers=tuple(rl_headers),
            )

        if cached is not None:
            replay_headers = [
                *rl_headers,
                ("Idempotency-Replayed", "true"),
            ]
            if cached.location:
                replay_headers.append(("Location", cached.location))
            return ApiReply(
                status=cached.status,
                body=dict(cached.body),
                headers=tuple(replay_headers),
            )

        nights = payload.get("nights")
        if (
            isinstance(nights, bool)
            or not isinstance(nights, int)
            or nights < 1
        ):
            return ApiReply(
                status=422,
                content_type=PROBLEM_CONTENT_TYPE,
                body={
                    "type": "https://api.sakurainn.example/problems/validation",
                    "title": "Validation Failed",
                    "status": 422,
                    "detail": "nights must be a positive integer.",
                    "instance": "/bookings",
                },
                headers=tuple(rl_headers),
            )

        booking_id = f"bk-{len(self._bookings) + 1:04d}"
        booking = {
            "id": booking_id,
            "room_id": str(payload.get("room_id", "")),
            "guest_name": str(payload.get("guest_name", "")),
            "nights": nights,
            "total_yen": nights * 14000,
        }
        self._bookings.append(booking)
        location = f"/bookings/{booking_id}"
        self._idempotency.save(
            scoped_key, req_hash, status=201, body=booking, location=location
        )
        return ApiReply(
            status=201,
            body=booking,
            headers=(
                *rl_headers,
                ("Location", location),
                ("Idempotency-Replayed", "false"),
            ),
        )

    def __call__(
        self,
        environ: dict[str, Any],
        start_response: Callable[[str, list[tuple[str, str]]], Any],
    ) -> Iterable[bytes]:
        method = str(environ.get("REQUEST_METHOD", "GET")).upper()
        path = str(environ.get("PATH_INFO", "/"))
        client_id = str(environ.get("HTTP_X_CLIENT_ID", "anonymous"))
        idem_key = environ.get("HTTP_IDEMPOTENCY_KEY")
        length = int(environ.get("CONTENT_LENGTH") or 0)
        raw = environ["wsgi.input"].read(length) if length > 0 else b""

        if method == "POST" and path == "/bookings":
            try:
                parsed = json.loads(raw.decode("utf-8"))
            except UnicodeDecodeError, json.JSONDecodeError:
                reply = ApiReply(
                    status=400,
                    content_type=PROBLEM_CONTENT_TYPE,
                    body={"title": "Malformed JSON", "status": 400},
                )
            else:
                if not isinstance(parsed, dict):
                    reply = ApiReply(
                        status=400,
                        content_type=PROBLEM_CONTENT_TYPE,
                        body={"title": "JSON object required", "status": 400},
                    )
                else:
                    reply = self.handle_post_booking(
                        client_id=client_id,
                        idempotency_key=(
                            None if idem_key is None else str(idem_key)
                        ),
                        payload=parsed,
                    )
        else:
            reply = ApiReply(
                status=404,
                content_type=PROBLEM_CONTENT_TYPE,
                body={"title": "Not Found", "status": 404},
            )

        encoded = json.dumps(reply.body, sort_keys=True).encode("utf-8")
        headers = [
            ("Content-Type", reply.content_type),
            ("Content-Length", str(len(encoded))),
            *reply.headers,
        ]
        phrase = HTTPStatus(reply.status).phrase
        start_response(f"{reply.status} {phrase}", headers)
        return [encoded]


def call_wsgi(
    app: ResilientBookingApp,
    *,
    client_id: str,
    idempotency_key: str | None,
    payload: dict[str, Any],
) -> tuple[str, dict[str, str], dict[str, Any]]:
    raw = json.dumps(payload).encode("utf-8")
    environ: dict[str, Any] = {
        "REQUEST_METHOD": "POST",
        "PATH_INFO": "/bookings",
        "HTTP_X_CLIENT_ID": client_id,
        "CONTENT_LENGTH": str(len(raw)),
        "wsgi.input": io.BytesIO(raw),
    }
    if idempotency_key is not None:
        environ["HTTP_IDEMPOTENCY_KEY"] = idempotency_key

    status_out = ""
    headers_out: dict[str, str] = {}

    def start_response(status: str, headers: list[tuple[str, str]]) -> None:
        nonlocal status_out, headers_out
        status_out = status
        headers_out = dict(headers)

    body_bytes = b"".join(app(environ, start_response))
    return status_out, headers_out, json.loads(body_bytes.decode("utf-8"))


if __name__ == "__main__":
    now = 1000.0
    app = ResilientBookingApp(
        capacity=3, refill_per_sec=0.5, clock=lambda: now
    )
    req = {"room_id": "rm-301", "guest_name": "Aoi Tanaka", "nights": 2}

    st, hdrs, body = call_wsgi(
        app, client_id="web-1", idempotency_key="order-99", payload=req
    )
    print(
        f"1st POST -> {st} | id={body['id']} "
        f"| replayed={hdrs['Idempotency-Replayed']} "
        f"| remaining={hdrs['RateLimit-Remaining']}"
    )

    # Simulated timeout retry with identical key & body -> exact replay!
    st, hdrs, body = call_wsgi(
        app, client_id="web-1", idempotency_key="order-99", payload=req
    )
    print(
        f"Retry POST -> {st} | id={body['id']} "
        f"| replayed={hdrs['Idempotency-Replayed']} "
        f"| bookings_created={app.booking_count}"
    )

    # Reusing same key with modified nights -> 409 Conflict!
    st, hdrs, body = call_wsgi(
        app,
        client_id="web-1",
        idempotency_key="order-99",
        payload={**req, "nights": 5},
    )
    print(
        f"Mismatch POST -> {st} | title={body['title']} "
        f"| remaining={hdrs['RateLimit-Remaining']}"
    )

    # 4th immediate call exceeds burst capacity=3 -> 429 Too Many Requests!
    st, hdrs, body = call_wsgi(
        app, client_id="web-1", idempotency_key="order-100", payload=req
    )
    print(f"Burst 4th POST -> {st} | Retry-After={hdrs.get('Retry-After')}s")
