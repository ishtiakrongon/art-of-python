"""Complete Reference: Raw HTTP/1.1 Parser & Conditional ETag Responder."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field

VALID_METHODS = frozenset({"GET", "HEAD", "POST", "PUT", "PATCH", "DELETE"})

REASON_PHRASES: dict[int, str] = {
    200: "OK",
    201: "Created",
    204: "No Content",
    304: "Not Modified",
    400: "Bad Request",
    404: "Not Found",
    405: "Method Not Allowed",
    406: "Not Acceptable",
}


class HttpParseError(ValueError):
    """Raised when raw bytes violate HTTP/1.1 wire framing rules."""


@dataclass(frozen=True, slots=True)
class HttpRequest:
    method: str
    target: str
    version: str
    headers: dict[str, str]
    body: bytes

    def header(self, name: str, default: str | None = None) -> str | None:
        return self.headers.get(name.lower(), default)


@dataclass(frozen=True, slots=True)
class HttpResponse:
    status_code: int
    headers: dict[str, str] = field(default_factory=dict)
    body: bytes = b""

    def __post_init__(self) -> None:
        if not 100 <= self.status_code <= 599:
            raise ValueError("status_code must be between 100 and 599.")
        for key, value in self.headers.items():
            if "\r" in key or "\n" in key or "\r" in value or "\n" in value:
                raise ValueError("CRLF header injection detected.")


def parse_http_request(raw: bytes) -> HttpRequest:
    """Parse raw HTTP/1.1 bytes into a validated HttpRequest."""
    head_bytes, sep, remainder = raw.partition(b"\r\n\r\n")
    if not sep:
        raise HttpParseError("Missing CRLF-CRLF header/body delimiter.")

    try:
        lines = head_bytes.decode("ascii").split("\r\n")
    except UnicodeDecodeError as exc:
        raise HttpParseError("HTTP headers must be valid ASCII.") from exc

    parts = lines[0].split(" ")
    if len(parts) != 3:
        raise HttpParseError(f"Malformed request line: {lines[0]!r}")
    method, target, version = parts
    if method not in VALID_METHODS:
        raise HttpParseError(f"Unsupported HTTP method: {method!r}")
    if not target.startswith("/"):
        raise HttpParseError(f"Target must start with '/': {target}")
    if version != "HTTP/1.1":
        raise HttpParseError(f"Expected HTTP/1.1, got {version!r}")

    headers: dict[str, str] = {}
    for line in lines[1:]:
        name, colon, value = line.partition(":")
        if not colon or not name.strip():
            raise HttpParseError(f"Malformed header line: {line!r}")
        headers[name.strip().lower()] = value.strip()

    if "host" not in headers:
        raise HttpParseError("HTTP/1.1 requires a Host header.")

    raw_len = headers.get("content-length", "0")
    try:
        content_length = int(raw_len)
    except ValueError as exc:
        raise HttpParseError(f"Invalid Content-Length: {raw_len!r}") from exc
    if content_length < 0:
        raise HttpParseError("Content-Length must be non-negative.")
    if len(remainder) < content_length:
        raise HttpParseError(
            f"Truncated body: expected {content_length} bytes, "
            f"got {len(remainder)}."
        )

    return HttpRequest(
        method=method,
        target=target,
        version=version,
        headers=headers,
        body=remainder[:content_length],
    )


def serialize_http_response(
    response: HttpResponse,
    *,
    omit_body: bool = False,
) -> bytes:
    """Serialize an HttpResponse into RFC 9112 HTTP/1.1 wire bytes."""
    reason = REASON_PHRASES.get(response.status_code, "Unknown")
    headers = dict(response.headers)
    no_body_status = response.status_code in {204, 304}

    if not no_body_status:
        headers.setdefault("Content-Length", str(len(response.body)))

    lines = [f"HTTP/1.1 {response.status_code} {reason}"]
    lines.extend(f"{k}: {v}" for k, v in headers.items())
    head = ("\r\n".join(lines) + "\r\n\r\n").encode("ascii")

    if no_body_status or omit_body:
        return head
    return head + response.body


def compute_etag(payload: bytes) -> str:
    """Build a strong quoted SHA-256 ETag."""
    digest = hashlib.sha256(payload).hexdigest()[:16]
    return f'"{digest}"'


def etag_matches(if_none_match: str | None, current_etag: str) -> bool:
    """Evaluate If-None-Match against the current strong ETag."""
    if not if_none_match:
        return False
    for raw_tag in if_none_match.split(","):
        tag = raw_tag.strip()
        cleaned = tag[2:] if tag.startswith("W/") else tag
        if tag == "*" or cleaned == current_etag:
            return True
    return False


def negotiate_media_type(accept_header: str | None) -> str | None:
    """Select application/json or text/plain from an Accept header."""
    if not accept_header or "*/*" in accept_header:
        return "application/json"
    lowered = accept_header.lower()
    if "application/json" in lowered:
        return "application/json"
    if "text/plain" in lowered:
        return "text/plain"
    return None


def encode_resource(data: dict[str, object], media_type: str) -> bytes:
    """Serialize a resource dictionary into JSON or plain text bytes."""
    if media_type == "application/json":
        text = json.dumps(data, sort_keys=True, separators=(",", ":"))
        return text.encode("utf-8")
    lines = [f"{k}={v}" for k, v in sorted(data.items())]
    return ("\n".join(lines) + "\n").encode("utf-8")


class HttpEngine:
    """In-memory HTTP/1.1 wire engine supporting ETag & idempotent PUT."""

    def __init__(
        self, initial_resources: dict[str, dict[str, object]] | None = None
    ) -> None:
        self._resources: dict[str, dict[str, object]] = (
            {k: dict(v) for k, v in initial_resources.items()}
            if initial_resources
            else {}
        )

    def handle_raw(self, raw_request: bytes) -> bytes:
        """Process raw HTTP/1.1 request bytes and return wire response."""
        try:
            req = parse_http_request(raw_request)
        except HttpParseError as exc:
            err = HttpResponse(
                400,
                {"Content-Type": "text/plain"},
                f"Bad Request: {exc}".encode(),
            )
            return serialize_http_response(err)

        resp = self._dispatch(req)
        return serialize_http_response(resp, omit_body=(req.method == "HEAD"))

    def _dispatch(self, req: HttpRequest) -> HttpResponse:
        if req.method in {"GET", "HEAD"}:
            return self._handle_read(req)
        if req.method == "PUT":
            return self._handle_put(req)
        if req.method == "DELETE":
            return self._handle_delete(req)
        return HttpResponse(
            405,
            {"Allow": "GET, HEAD, PUT, DELETE"},
            b"Method Not Allowed",
        )

    def _handle_read(self, req: HttpRequest) -> HttpResponse:
        record = self._resources.get(req.target)
        if record is None:
            return HttpResponse(
                404, {"Content-Type": "text/plain"}, b"Not Found"
            )
        media_type = negotiate_media_type(req.header("accept"))
        if media_type is None:
            return HttpResponse(
                406, {"Content-Type": "text/plain"}, b"Not Acceptable"
            )

        payload = encode_resource(record, media_type)
        etag = compute_etag(payload)
        cache_headers = {
            "ETag": etag,
            "Cache-Control": "public, max-age=60, must-revalidate",
            "Vary": "Accept",
        }
        if etag_matches(req.header("if-none-match"), etag):
            return HttpResponse(304, cache_headers, b"")

        return HttpResponse(
            200,
            {**cache_headers, "Content-Type": media_type},
            payload,
        )

    def _handle_put(self, req: HttpRequest) -> HttpResponse:
        try:
            parsed = json.loads(req.body.decode("utf-8"))
        except UnicodeDecodeError, json.JSONDecodeError:
            return HttpResponse(
                400, {"Content-Type": "text/plain"}, b"Invalid JSON body"
            )
        if not isinstance(parsed, dict):
            return HttpResponse(
                400,
                {"Content-Type": "text/plain"},
                b"JSON object required",
            )
        existed = req.target in self._resources
        self._resources[req.target] = dict(parsed)
        payload = encode_resource(
            self._resources[req.target], "application/json"
        )
        return HttpResponse(
            200 if existed else 201,
            {
                "Content-Type": "application/json",
                "ETag": compute_etag(payload),
            },
            payload,
        )

    def _handle_delete(self, req: HttpRequest) -> HttpResponse:
        self._resources.pop(req.target, None)
        return HttpResponse(204, {}, b"")


if __name__ == "__main__":
    engine = HttpEngine(
        {"/rooms/402": {"room": "402", "rate_yen": 18500, "status": "open"}}
    )
    req1 = (
        b"GET /rooms/402 HTTP/1.1\r\n"
        b"Host: api.staygrid.example\r\n"
        b"Accept: application/json\r\n\r\n"
    )
    raw_resp1 = engine.handle_raw(req1)
    head1, _, body1 = raw_resp1.partition(b"\r\n\r\n")
    etag_line = [
        line
        for line in head1.decode("ascii").split("\r\n")
        if line.startswith("ETag:")
    ][0]
    etag_val = etag_line.split(": ", 1)[1]
    print(
        f"1st GET: {head1.decode('ascii').splitlines()[0]} | {len(body1)} B"
    )
    print(f"  {etag_line}")

    req2 = (
        b"GET /rooms/402 HTTP/1.1\r\n"
        b"Host: api.staygrid.example\r\n"
        b"If-None-Match: " + etag_val.encode("ascii") + b"\r\n\r\n"
    )
    raw_resp2 = engine.handle_raw(req2)
    head2, _, body2 = raw_resp2.partition(b"\r\n\r\n")
    print(
        f"2nd GET: {head2.decode('ascii').splitlines()[0]} | {len(body2)} B"
    )

    req3 = b"HEAD /rooms/402 HTTP/1.1\r\nHost: api.staygrid.example\r\n\r\n"
    raw_resp3 = engine.handle_raw(req3)
    head3, _, body3 = raw_resp3.partition(b"\r\n\r\n")
    print(
        f"HEAD   : {head3.decode('ascii').splitlines()[0]} | {len(body3)} B"
    )
