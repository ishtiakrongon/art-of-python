"""Milestone 3: Composable onion middleware pipeline & structured logging."""

from __future__ import annotations

import json
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any


class HttpError(Exception):
    """Explicit domain/HTTP error translated into a structured JSON reply."""

    def __init__(self, status_code: int, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.message = message


@dataclass(slots=True)
class Request:
    method: str
    path: str
    headers: dict[str, str] = field(default_factory=dict)
    state: dict[str, Any] = field(default_factory=dict)

    def header(self, name: str, default: str | None = None) -> str | None:
        return self.headers.get(name.lower(), default)


@dataclass(slots=True)
class Response:
    status_code: int = 200
    body: bytes = b""
    headers: dict[str, str] = field(default_factory=dict)

    @classmethod
    def json(cls, payload: Any, status_code: int = 200) -> Response:
        return cls(
            status_code,
            json.dumps(payload, sort_keys=True).encode("utf-8"),
            {"Content-Type": "application/json; charset=utf-8"},
        )


Handler = Callable[[Request], Response]
Middleware = Callable[[Request, Handler], Response]


def build_onion(handler: Handler, middlewares: list[Middleware]) -> Handler:
    """Wrap handler with middlewares[0] on the outside of the onion."""
    wrapped = handler
    for mw in reversed(middlewares):
        next_layer = wrapped

        def layer(
            req: Request,
            _mw: Middleware = mw,
            _next: Handler = next_layer,
        ) -> Response:
            return _mw(req, _next)

        wrapped = layer
    return wrapped


def request_id_middleware(req: Request, call_next: Handler) -> Response:
    req_id = req.header("x-request-id") or f"req-{uuid.uuid4().hex[:8]}"
    req.state["request_id"] = req_id
    resp = call_next(req)
    resp.headers["X-Request-Id"] = req_id
    return resp


def make_timing_logger_middleware(
    log_sink: list[str],
    clock: Callable[[], float] = time.perf_counter,
) -> Middleware:
    def middleware(req: Request, call_next: Handler) -> Response:
        start = clock()
        resp = call_next(req)
        elapsed_ms = round((clock() - start) * 1000, 3)
        resp.headers["X-Process-Time-Ms"] = f"{elapsed_ms:.3f}"
        record = {
            "event": "http_request",
            "method": req.method,
            "path": req.path,
            "status": resp.status_code,
            "duration_ms": elapsed_ms,
            "request_id": req.state.get("request_id", "-"),
        }
        log_sink.append(json.dumps(record, sort_keys=True))
        return resp

    return middleware


def error_boundary_middleware(req: Request, call_next: Handler) -> Response:
    try:
        return call_next(req)
    except HttpError as exc:
        return Response.json(
            {
                "error": exc.message,
                "request_id": req.state.get("request_id", "-"),
            },
            status_code=exc.status_code,
        )
    except Exception:
        # Never leak internal tracebacks or secrets to untrusted clients!
        return Response.json(
            {
                "error": "Internal Server Error",
                "request_id": req.state.get("request_id", "-"),
            },
            status_code=500,
        )


def make_cors_middleware(allowed_origin: str = "*") -> Middleware:
    def middleware(req: Request, call_next: Handler) -> Response:
        resp = call_next(req)
        resp.headers["Access-Control-Allow-Origin"] = allowed_origin
        resp.headers["Access-Control-Allow-Methods"] = (
            "GET, POST, PUT, DELETE, OPTIONS"
        )
        return resp

    return middleware


if __name__ == "__main__":
    logs: list[str] = []

    def boom(_req: Request) -> Response:
        raise RuntimeError("secret-db-password-leaked")

    pipeline = build_onion(
        boom,
        [
            request_id_middleware,
            make_timing_logger_middleware(logs),
            make_cors_middleware("https://staygrid.example"),
            error_boundary_middleware,
        ],
    )
    res = pipeline(Request("GET", "/crash", {"x-request-id": "req-demo1"}))
    print(f"Status: {res.status_code} | Body: {res.body.decode()}")
    print(f"Log   : {logs[0]}")
