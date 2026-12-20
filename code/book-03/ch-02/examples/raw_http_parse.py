"""Parse raw HTTP/1.1 request bytes from first principles."""

from __future__ import annotations


def parse_raw_http_request(
    raw: bytes,
) -> tuple[str, str, dict[str, str], bytes]:
    """Split an HTTP/1.1 message at CRLF-CRLF and inspect headers/body."""
    head, sep, rest = raw.partition(b"\r\n\r\n")
    if not sep:
        raise ValueError("Missing CRLF-CRLF header terminator.")

    lines = head.decode("ascii").split("\r\n")
    method, target, version = lines[0].split(" ", 2)
    if version != "HTTP/1.1":
        raise ValueError(f"Unsupported HTTP version: {version}")

    headers: dict[str, str] = {}
    for line in lines[1:]:
        name, colon, value = line.partition(":")
        if not colon:
            raise ValueError(f"Malformed header line: {line!r}")
        # HTTP header field names are case-insensitive (RFC 9110).
        headers[name.strip().lower()] = value.strip()

    content_length = int(headers.get("content-length", "0"))
    body = rest[:content_length]
    return method, target, headers, body


if __name__ == "__main__":
    sample = (
        b"POST /rooms/402/notes HTTP/1.1\r\n"
        b"Host: api.staygrid.example\r\n"
        b"Content-Type: application/json\r\n"
        b"Content-Length: 23\r\n"
        b"\r\n"
        b'{"note":"late arrival"}'
    )
    method, target, headers, body = parse_raw_http_request(sample)
    print(f"{method} {target} | host={headers['host']}")
    print(f"body ({len(body)} bytes): {body.decode('utf-8')}")
