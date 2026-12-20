"""Minimal PEP 3333 WSGI callable tested in-process without any socket."""

from __future__ import annotations

import io
from collections.abc import Callable, Iterable
from typing import Any

StartResponse = Callable[[str, list[tuple[str, str]]], Any]
WSGIEnviron = dict[str, Any]


def hello_wsgi_app(
    environ: WSGIEnviron,
    start_response: StartResponse,
) -> Iterable[bytes]:
    """Raw PEP 3333 WSGI application returning bytes."""
    method = environ["REQUEST_METHOD"]
    path = environ.get("PATH_INFO", "/")
    body = f"Hello from WSGI: {method} {path}\n".encode()
    headers = [
        ("Content-Type", "text/plain; charset=utf-8"),
        ("Content-Length", str(len(body))),
    ]
    start_response("200 OK", headers)
    return [body]


def invoke_wsgi_in_process(
    app: Callable[[WSGIEnviron, StartResponse], Iterable[bytes]],
    method: str,
    path: str,
) -> tuple[str, list[tuple[str, str]], bytes]:
    """Call any WSGI app directly in RAM — zero TCP ports opened."""
    captured: dict[str, Any] = {}

    def start_response(
        status: str, headers: list[tuple[str, str]]
    ) -> Callable[[bytes], None]:
        captured["status"] = status
        captured["headers"] = headers
        return lambda _chunk: None

    environ: WSGIEnviron = {
        "REQUEST_METHOD": method,
        "PATH_INFO": path,
        "QUERY_STRING": "",
        "SERVER_NAME": "testserver",
        "SERVER_PORT": "80",
        "wsgi.version": (1, 0),
        "wsgi.url_scheme": "http",
        "wsgi.input": io.BytesIO(b""),
        "wsgi.errors": io.StringIO(),
        "wsgi.multithread": False,
        "wsgi.multiprocess": False,
        "wsgi.run_once": False,
    }
    chunks = list(app(environ, start_response))
    return captured["status"], captured["headers"], b"".join(chunks)


if __name__ == "__main__":
    status, headers, body = invoke_wsgi_in_process(
        hello_wsgi_app, "GET", "/health"
    )
    print(f"Status : {status}")
    print(f"Headers: {headers}")
    print(f"Body   : {body.decode().strip()}")
