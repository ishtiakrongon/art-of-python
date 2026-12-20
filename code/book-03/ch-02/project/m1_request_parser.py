"""Milestone 1: Strict RFC 9112 HTTP/1.1 raw request byte parser."""

from __future__ import annotations

from dataclasses import dataclass

VALID_METHODS = frozenset({"GET", "HEAD", "POST", "PUT", "PATCH", "DELETE"})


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
        """Case-insensitive header lookup."""
        return self.headers.get(name.lower(), default)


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
        raise HttpParseError(
            f"Origin-form target must start with '/': {target}"
        )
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


if __name__ == "__main__":
    raw_req = (
        b"GET /rooms/402 HTTP/1.1\r\n"
        b"Host: api.staygrid.example\r\n"
        b"Accept: application/json\r\n"
        b"\r\n"
    )
    req = parse_http_request(raw_req)
    print(f"Parsed: {req.method} {req.target} ({req.version})")
    print(f"Host={req.header('HOST')} Accept={req.header('accept')}")
