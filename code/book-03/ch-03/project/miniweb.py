"""Complete Reference: Typed WSGI Micro-Framework (miniweb)."""

from __future__ import annotations

import io
import json
import re
import time
import uuid
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from http import HTTPStatus
from typing import Any
from urllib.parse import parse_qs, urlsplit

WSGIEnviron = dict[str, Any]
StartResponse = Callable[[str, list[tuple[str, str]]], Any]
PARAM_PATTERN = re.compile(r"\{([a-zA-Z_][a-zA-Z0-9_]*)\}")


class HttpError(Exception):
    """Expected HTTP error converted cleanly to JSON by ErrorBoundary."""

    def __init__(self, status_code: int, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.message = message


@dataclass(slots=True)
class Request:
    method: str
    path: str
    query_params: dict[str, list[str]]
    headers: dict[str, str]
    body: bytes
    path_params: dict[str, str] = field(default_factory=dict)
    state: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_wsgi_environ(cls, environ: WSGIEnviron) -> Request:
        headers: dict[str, str] = {}
        for key, value in environ.items():
            if key.startswith("HTTP_"):
                headers[key[5:].replace("_", "-").lower()] = str(value)
            elif key in {"CONTENT_TYPE", "CONTENT_LENGTH"} and value:
                headers[key.replace("_", "-").lower()] = str(value)

        raw_len = headers.get("content-length", "0")
        content_length = int(raw_len) if raw_len.isdigit() else 0
        stream = environ.get("wsgi.input")
        body = (
            stream.read(content_length)
            if stream is not None and content_length > 0
            else b""
        )
        return cls(
            method=str(environ["REQUEST_METHOD"]).upper(),
            path=str(environ.get("PATH_INFO", "/")) or "/",
            query_params=parse_qs(str(environ.get("QUERY_STRING", ""))),
            headers=headers,
            body=body,
        )

    def header(self, name: str, default: str | None = None) -> str | None:
        return self.headers.get(name.lower(), default)

    def json(self) -> Any:
        try:
            return json.loads(self.body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise HttpError(400, "Invalid JSON payload.") from exc


@dataclass(slots=True)
class Response:
    status_code: int = 200
    body: bytes = b""
    headers: dict[str, str] = field(default_factory=dict)

    @classmethod
    def text(
        cls,
        content: str,
        status_code: int = 200,
        headers: dict[str, str] | None = None,
    ) -> Response:
        merged = {"Content-Type": "text/plain; charset=utf-8"}
        if headers:
            merged.update(headers)
        return cls(status_code, content.encode("utf-8"), merged)

    @classmethod
    def json(
        cls,
        payload: Any,
        status_code: int = 200,
        headers: dict[str, str] | None = None,
    ) -> Response:
        encoded = json.dumps(payload, sort_keys=True).encode("utf-8")
        merged = {"Content-Type": "application/json; charset=utf-8"}
        if headers:
            merged.update(headers)
        return cls(status_code, encoded, merged)

    def wsgi_status_line(self) -> str:
        return f"{self.status_code} {HTTPStatus(self.status_code).phrase}"

    def wsgi_headers(self) -> list[tuple[str, str]]:
        merged = dict(self.headers)
        merged.setdefault("Content-Length", str(len(self.body)))
        return list(merged.items())


Handler = Callable[[Request], Response]
Middleware = Callable[[Request, Handler], Response]


@dataclass(frozen=True, slots=True)
class Route:
    method: str
    template: str
    regex: re.Pattern[str]
    handler: Handler


def compile_template(template: str) -> re.Pattern[str]:
    if not template.startswith("/"):
        raise ValueError("Route template must start with '/'.")
    pieces: list[str] = []
    cursor = 0
    for match in PARAM_PATTERN.finditer(template):
        pieces.append(re.escape(template[cursor : match.start()]))
        pieces.append(f"(?P<{match.group(1)}>[^/]+)")
        cursor = match.end()
    pieces.append(re.escape(template[cursor:]))
    return re.compile("^" + "".join(pieces) + "$")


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
        entry = {
            "event": "http_request",
            "method": req.method,
            "path": req.path,
            "status": resp.status_code,
            "duration_ms": elapsed_ms,
            "request_id": req.state.get("request_id", "-"),
        }
        log_sink.append(json.dumps(entry, sort_keys=True))
        return resp

    return middleware


def make_cors_middleware(allowed_origin: str = "*") -> Middleware:
    def middleware(req: Request, call_next: Handler) -> Response:
        resp = call_next(req)
        resp.headers["Access-Control-Allow-Origin"] = allowed_origin
        resp.headers["Access-Control-Allow-Methods"] = (
            "GET, POST, PUT, DELETE, OPTIONS"
        )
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
        return Response.json(
            {
                "error": "Internal Server Error",
                "request_id": req.state.get("request_id", "-"),
            },
            status_code=500,
        )


class MiniWebApp:
    """PEP 3333 WSGI micro-framework with typed routing & onion middleware."""

    def __init__(self) -> None:
        self._routes: list[Route] = []
        self._middlewares: list[Middleware] = []

    def use(self, middleware: Middleware) -> None:
        self._middlewares.append(middleware)

    def route(
        self, method: str, template: str
    ) -> Callable[[Handler], Handler]:
        def decorator(func: Handler) -> Handler:
            self._routes.append(
                Route(
                    method=method.upper(),
                    template=template,
                    regex=compile_template(template),
                    handler=func,
                )
            )
            return func

        return decorator

    def _dispatch(self, req: Request) -> Response:
        allowed: set[str] = set()
        for route in self._routes:
            matched = route.regex.match(req.path)
            if matched is None:
                continue
            if route.method == req.method:
                req.path_params = matched.groupdict()
                return route.handler(req)
            allowed.add(route.method)

        if allowed:
            return Response.json(
                {"error": "Method Not Allowed"},
                status_code=405,
                headers={"Allow": ", ".join(sorted(allowed))},
            )
        return Response.json({"error": "Not Found"}, status_code=404)

    def _build_pipeline(self) -> Handler:
        pipeline: Handler = self._dispatch
        for mw in reversed(self._middlewares):
            next_layer = pipeline

            def layer(
                req: Request,
                _mw: Middleware = mw,
                _next: Handler = next_layer,
            ) -> Response:
                return _mw(req, _next)

            pipeline = layer
        return pipeline

    def __call__(
        self,
        environ: WSGIEnviron,
        start_response: StartResponse,
    ) -> Iterable[bytes]:
        req = Request.from_wsgi_environ(environ)
        resp = self._build_pipeline()(req)
        start_response(resp.wsgi_status_line(), resp.wsgi_headers())
        return [resp.body]


@dataclass(frozen=True, slots=True)
class ClientResult:
    status_code: int
    status_line: str
    headers: dict[str, str]
    body: bytes

    def json(self) -> Any:
        return json.loads(self.body.decode("utf-8"))


class TestClient:
    """In-process WSGI test harness — zero OS ports opened."""

    def __init__(self, app: MiniWebApp) -> None:
        self._app = app

    def request(
        self,
        method: str,
        url: str,
        *,
        headers: dict[str, str] | None = None,
        json_body: Any = None,
    ) -> ClientResult:
        split = urlsplit(url)
        body_bytes = (
            json.dumps(json_body).encode("utf-8")
            if json_body is not None
            else b""
        )
        environ: WSGIEnviron = {
            "REQUEST_METHOD": method.upper(),
            "PATH_INFO": split.path or "/",
            "QUERY_STRING": split.query,
            "SERVER_NAME": "testserver",
            "SERVER_PORT": "80",
            "wsgi.version": (1, 0),
            "wsgi.url_scheme": "http",
            "wsgi.input": io.BytesIO(body_bytes),
            "wsgi.errors": io.StringIO(),
            "wsgi.multithread": False,
            "wsgi.multiprocess": False,
            "wsgi.run_once": False,
        }
        if json_body is not None:
            environ["CONTENT_TYPE"] = "application/json"
            environ["CONTENT_LENGTH"] = str(len(body_bytes))
        for key, value in (headers or {}).items():
            upper = key.upper().replace("-", "_")
            if upper in {"CONTENT_TYPE", "CONTENT_LENGTH"}:
                environ[upper] = value
            else:
                environ[f"HTTP_{upper}"] = value

        captured: dict[str, Any] = {}

        def start_response(
            status: str, resp_headers: list[tuple[str, str]]
        ) -> Callable[[bytes], None]:
            captured["status"] = status
            captured["headers"] = {k.lower(): v for k, v in resp_headers}
            return lambda _b: None

        chunks = list(self._app(environ, start_response))
        status_line = str(captured["status"])
        return ClientResult(
            status_code=int(status_line.split(" ", 1)[0]),
            status_line=status_line,
            headers=captured["headers"],
            body=b"".join(chunks),
        )


def build_demo_app(log_sink: list[str]) -> MiniWebApp:
    app = MiniWebApp()
    app.use(request_id_middleware)
    app.use(make_timing_logger_middleware(log_sink))
    app.use(make_cors_middleware("https://staygrid.example"))
    app.use(error_boundary_middleware)

    rooms: dict[str, dict[str, Any]] = {
        "402": {"room_id": "402", "rate_yen": 18500, "notes": []}
    }

    @app.route("GET", "/rooms/{room_id}")
    def get_room(req: Request) -> Response:
        room = rooms.get(req.path_params["room_id"])
        if room is None:
            raise HttpError(404, "Room not found.")
        return Response.json(room)

    @app.route("POST", "/rooms/{room_id}/notes")
    def add_note(req: Request) -> Response:
        room = rooms.get(req.path_params["room_id"])
        if room is None:
            raise HttpError(404, "Room not found.")
        payload = req.json()
        note = str(payload.get("note", "")).strip()
        if not note:
            raise HttpError(400, "Field 'note' is required.")
        room["notes"].append(note)
        return Response.json({"room_id": room["room_id"], "note": note}, 201)

    @app.route("GET", "/boom")
    def crash(_req: Request) -> Response:
        raise RuntimeError("sensitive internal stack details")

    return app


if __name__ == "__main__":
    logs: list[str] = []
    client = TestClient(build_demo_app(logs))

    r1 = client.request("GET", "/rooms/402", headers={"X-Request-Id": "r-1"})
    r2 = client.request(
        "POST",
        "/rooms/402/notes",
        headers={"X-Request-Id": "r-2"},
        json_body={"note": "late check-in"},
    )
    r3 = client.request(
        "DELETE", "/rooms/402", headers={"X-Request-Id": "r-3"}
    )
    r4 = client.request("GET", "/boom", headers={"X-Request-Id": "r-4"})

    print(f"GET /rooms/402        -> {r1.status_code} {r1.json()}")
    print(f"POST /rooms/402/notes -> {r2.status_code} {r2.json()}")
    print(
        f"DELETE /rooms/402     -> {r3.status_code} "
        f"Allow={r3.headers['allow']}"
    )
    print(f"GET /boom             -> {r4.status_code} {r4.json()}")
    print(f"Structured logs       -> {len(logs)} JSON entries captured")
