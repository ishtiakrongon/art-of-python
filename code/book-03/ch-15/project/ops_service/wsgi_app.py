"""PEP 3333 WSGI adapter with routing, rate limiting & RFC 9457 errors."""

from __future__ import annotations

import io
import json
import secrets
import sqlite3
import time
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from http import HTTPStatus
from urllib.parse import parse_qs

from .auth import PasswordHasher, SignedTokenService
from .config import OpsConfig
from .migrations import apply_migrations, open_connection
from .models import (
    AppError,
    NotFoundError,
    ProblemDetail,
    RateLimitError,
    Room,
    ValidationError,
)
from .repository import OpsRepository
from .resilience import (
    JsonLogSink,
    MetricsRegistry,
    TokenBucketLimiter,
    TtlLruCache,
)
from .service import OpsService

StartResponse = Callable[
    [str, list[tuple[str, str]]], Callable[[bytes], object]
]


@dataclass(frozen=True)
class WsgiResponse:
    """Captured in-process WSGI HTTP response for deterministic testing."""

    status_code: int
    headers: dict[str, str]
    body: bytes

    def json(self) -> dict[str, object]:
        parsed = json.loads(self.body.decode("utf-8"))
        assert isinstance(parsed, dict)
        return parsed


class OpsApplication:
    """Zero-dependency WSGI application serving the Hotel Operations API."""

    def __init__(
        self,
        config: OpsConfig,
        conn: sqlite3.Connection,
        service: OpsService,
        limiter: TokenBucketLimiter,
        logs: JsonLogSink,
        metrics: MetricsRegistry,
    ) -> None:
        self.config = config
        self.conn = conn
        self.service = service
        self.limiter = limiter
        self.logs = logs
        self.metrics = metrics

    def close(self) -> None:
        self.conn.close()

    def __call__(
        self,
        environ: dict[str, object],
        start_response: StartResponse,
    ) -> Iterable[bytes]:
        started = time.perf_counter()
        method = str(environ.get("REQUEST_METHOD", "GET")).upper()
        path = str(environ.get("PATH_INFO", "/"))
        query_raw = str(environ.get("QUERY_STRING", ""))
        request_id = str(
            environ.get("HTTP_X_REQUEST_ID") or f"req-{secrets.token_hex(4)}"
        )
        client_ip = str(environ.get("REMOTE_ADDR", "127.0.0.1"))
        extra_headers: list[tuple[str, str]] = [("X-Request-ID", request_id)]
        content_type = "application/json; charset=utf-8"

        try:
            if path not in {"/healthz", "/readyz"}:
                allowed, retry_after = self.limiter.allow(client_ip)
                if not allowed:
                    self.metrics.inc("http_rate_limited_total")
                    raise RateLimitError(
                        "Client rate limit exceeded.", retry_after
                    )

            status_code, payload, route_headers = self._route(
                method, path, query_raw, environ, request_id
            )
            extra_headers.extend(route_headers)
            raw_body = (
                b""
                if payload is None
                else json.dumps(payload, sort_keys=True).encode("utf-8")
            )
        except AppError as exc:
            status_code = exc.status_code
            content_type = "application/problem+json; charset=utf-8"
            if isinstance(exc, RateLimitError):
                extra_headers.append(("Retry-After", str(exc.retry_after_s)))
            problem = ProblemDetail(
                error_type=exc.error_type,
                title=exc.title,
                status=exc.status_code,
                detail=exc.detail,
                instance=path,
                request_id=request_id,
            )
            raw_body = json.dumps(problem.to_dict(), sort_keys=True).encode(
                "utf-8"
            )

        elapsed_ms = (time.perf_counter() - started) * 1000
        self.metrics.inc("http_requests_total")
        self.metrics.inc(f"http_status_{status_code}_total")
        self.metrics.observe_ms("http_request_ms", elapsed_ms)

        phrase = HTTPStatus(status_code).phrase
        headers = [
            ("Content-Type", content_type),
            ("Content-Length", str(len(raw_body))),
            *extra_headers,
        ]
        start_response(f"{status_code} {phrase}", headers)
        return [raw_body]

    def _read_json_body(
        self, environ: dict[str, object]
    ) -> dict[str, object]:
        raw_len = str(environ.get("CONTENT_LENGTH") or "0")
        length = int(raw_len) if raw_len.isdigit() else 0
        stream = environ.get("wsgi.input")
        if length == 0 or not isinstance(stream, io.IOBase):
            return {}
        raw = stream.read(length)
        try:
            data = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError) as exc:
            raise ValidationError("Request body must be valid JSON.") from exc
        if not isinstance(data, dict):
            raise ValidationError("JSON body must be an object.")
        return data

    def _route(
        self,
        method: str,
        path: str,
        query_raw: str,
        environ: dict[str, object],
        request_id: str,
    ) -> tuple[int, dict[str, object] | None, list[tuple[str, str]]]:
        auth_header = (
            str(environ["HTTP_AUTHORIZATION"])
            if "HTTP_AUTHORIZATION" in environ
            else None
        )
        segments = [seg for seg in path.strip("/").split("/") if seg]

        if method == "GET" and path == "/healthz":
            code, body = self.service.healthz()
            return code, body, []
        if method == "GET" and path == "/readyz":
            code, body = self.service.readyz()
            return code, body, []
        if method == "GET" and path == "/metrics":
            return 200, self.metrics.snapshot(), []

        if method == "POST" and path == "/v1/auth/login":
            data = self._read_json_body(environ)
            email = data.get("email")
            password = data.get("password")
            if not isinstance(email, str) or not isinstance(password, str):
                raise ValidationError("email and password strings required.")
            token = self.service.login(email, password, request_id=request_id)
            return 200, {"access_token": token, "token_type": "Bearer"}, []

        if method == "GET" and path == "/v1/rooms":
            return 200, {"items": self.service.list_rooms()}, []

        if len(segments) == 3 and segments[:2] == ["v1", "rooms"]:
            room_id = segments[2]
            if method == "GET":
                return (
                    200,
                    self.service.get_room(room_id, request_id=request_id),
                    [],
                )
            if method == "PATCH":
                claims = self.service.authenticate(auth_header)
                data = self._read_json_body(environ)
                rate = data.get("rate_yen")
                if not isinstance(rate, int):
                    raise ValidationError("rate_yen integer is required.")
                updated = self.service.update_room_rate(
                    claims, room_id, rate, request_id=request_id
                )
                return 200, updated, []

        if path == "/v1/bookings":
            claims = self.service.authenticate(auth_header)
            if method == "GET":
                params = parse_qs(query_raw)
                limit_str = params.get("limit", ["10"])[0]
                if not limit_str.isdigit():
                    raise ValidationError("limit must be a positive integer.")
                cursor = params.get("cursor", [None])[0]
                page = self.service.list_bookings(
                    claims,
                    limit=int(limit_str),
                    cursor=cursor,
                    request_id=request_id,
                )
                return 200, page, []
            if method == "POST":
                data = self._read_json_body(environ)
                room_id = data.get("room_id")
                check_in = data.get("check_in")
                check_out = data.get("check_out")
                notes = data.get("notes", "")
                if not (
                    isinstance(room_id, str)
                    and isinstance(check_in, str)
                    and isinstance(check_out, str)
                    and isinstance(notes, str)
                ):
                    raise ValidationError(
                        "room_id, check_in, and check_out strings required."
                    )
                idem_key = (
                    str(environ["HTTP_IDEMPOTENCY_KEY"])
                    if "HTTP_IDEMPOTENCY_KEY" in environ
                    else None
                )
                code, body, replayed = self.service.create_booking(
                    claims,
                    room_id=room_id,
                    check_in=check_in,
                    check_out=check_out,
                    notes=notes,
                    idempotency_key=idem_key,
                    request_id=request_id,
                )
                hdrs = [
                    ("X-Idempotent-Replay", "true" if replayed else "false")
                ]
                return code, body, hdrs

        if len(segments) == 3 and segments[:2] == ["v1", "bookings"]:
            claims = self.service.authenticate(auth_header)
            booking_id = segments[2]
            if method == "GET":
                return (
                    200,
                    self.service.get_booking(
                        claims, booking_id, request_id=request_id
                    ),
                    [],
                )
            if method == "PATCH":
                data = self._read_json_body(environ)
                status_raw = data.get("status")
                notes = data.get("notes")
                if status_raw is not None and not isinstance(status_raw, str):
                    raise ValidationError("status must be a string.")
                if notes is not None and not isinstance(notes, str):
                    raise ValidationError("notes must be a string.")
                updated = self.service.patch_booking(
                    claims,
                    booking_id,
                    status_raw=status_raw,
                    notes=notes,
                    request_id=request_id,
                )
                return 200, updated, []
            if method == "DELETE":
                self.service.delete_booking(
                    claims, booking_id, request_id=request_id
                )
                return 204, None, []

        raise NotFoundError(f"No route matches {method} {path}.")

    def dispatch(
        self,
        method: str,
        path: str,
        *,
        query_string: str = "",
        headers: dict[str, str] | None = None,
        json_body: dict[str, object] | None = None,
        remote_addr: str = "127.0.0.1",
    ) -> WsgiResponse:
        """Execute a full in-process WSGI call with zero OS socket binding."""
        raw = (
            json.dumps(json_body).encode("utf-8")
            if json_body is not None
            else b""
        )
        environ: dict[str, object] = {
            "REQUEST_METHOD": method.upper(),
            "PATH_INFO": path,
            "QUERY_STRING": query_string,
            "REMOTE_ADDR": remote_addr,
            "CONTENT_LENGTH": str(len(raw)),
            "wsgi.input": io.BytesIO(raw),
        }
        for key, value in (headers or {}).items():
            wsgi_key = "HTTP_" + key.upper().replace("-", "_")
            environ[wsgi_key] = value

        captured_status = "500 Internal Server Error"
        captured_headers: dict[str, str] = {}

        def start_response(
            status: str, response_headers: list[tuple[str, str]]
        ) -> Callable[[bytes], object]:
            nonlocal captured_status, captured_headers
            captured_status = status
            captured_headers = {k: v for k, v in response_headers}
            return lambda _chunk: None

        chunks = list(self(environ, start_response))
        status_code = int(captured_status.split(" ", maxsplit=1)[0])
        return WsgiResponse(
            status_code=status_code,
            headers=captured_headers,
            body=b"".join(chunks),
        )


def create_app(
    config: OpsConfig | None = None,
    *,
    epoch_clock: Callable[[], int] | None = None,
    monotonic_clock: Callable[[], float] | None = None,
) -> OpsApplication:
    """Composition root wiring migrations, repo, auth, cache, and WSGI."""
    cfg = config or OpsConfig()
    conn = open_connection(cfg.db_path)
    apply_migrations(conn)

    logs = JsonLogSink()
    metrics = MetricsRegistry()
    repo = OpsRepository(conn)
    hasher = PasswordHasher()
    tokens = SignedTokenService(
        cfg.signing_secret.encode("utf-8"),
        ttl_s=cfg.token_ttl_s,
        clock=epoch_clock,
    )
    room_cache: TtlLruCache[str, Room] = TtlLruCache(
        cfg.cache_max_size, cfg.cache_ttl_s, clock=monotonic_clock
    )
    limiter = TokenBucketLimiter(
        cfg.rate_limit_capacity,
        cfg.rate_limit_refill_per_s,
        clock=monotonic_clock,
    )
    service = OpsService(repo, hasher, tokens, room_cache, logs, metrics)
    logs.emit(
        "info", "ops_service.boot", request_id="boot", **cfg.safe_dict()
    )
    return OpsApplication(cfg, conn, service, limiter, logs, metrics)
