"""Milestone 1: Typed Request and Response wrappers over PEP 3333 WSGI."""

from __future__ import annotations

import io
import json
from dataclasses import dataclass, field
from http import HTTPStatus
from typing import Any
from urllib.parse import parse_qs

WSGIEnviron = dict[str, Any]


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
        """Parse a PEP 3333 WSGI environ dict into a typed Request."""
        headers: dict[str, str] = {}
        for key, value in environ.items():
            if key.startswith("HTTP_"):
                name = key[5:].replace("_", "-").lower()
                headers[name] = str(value)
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
        return json.loads(self.body.decode("utf-8"))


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
        phrase = HTTPStatus(self.status_code).phrase
        return f"{self.status_code} {phrase}"

    def wsgi_headers(self) -> list[tuple[str, str]]:
        merged = dict(self.headers)
        merged.setdefault("Content-Length", str(len(self.body)))
        return list(merged.items())


if __name__ == "__main__":
    sample_env: WSGIEnviron = {
        "REQUEST_METHOD": "POST",
        "PATH_INFO": "/rooms/402/notes",
        "QUERY_STRING": "notify=true",
        "HTTP_X_CLIENT": "desk-cli",
        "CONTENT_TYPE": "application/json",
        "CONTENT_LENGTH": "18",
        "wsgi.input": io.BytesIO(b'{"note":"checked"}'),
    }
    req = Request.from_wsgi_environ(sample_env)
    resp = Response.json({"received": req.json(), "query": req.query_params})
    print(f"Req : {req.method} {req.path} client={req.header('X-Client')}")
    print(f"Resp: {resp.wsgi_status_line()} | {resp.body.decode()}")
