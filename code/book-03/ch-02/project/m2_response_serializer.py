"""Milestone 2: RFC 9112 HTTP/1.1 response serializer with framing guards."""

from __future__ import annotations

from dataclasses import dataclass, field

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


def serialize_http_response(
    response: HttpResponse,
    *,
    omit_body: bool = False,
) -> bytes:
    """Serialize an HttpResponse into exact HTTP/1.1 wire bytes."""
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


if __name__ == "__main__":
    resp = HttpResponse(
        status_code=200,
        headers={"Content-Type": "application/json"},
        body=b'{"status":"ready"}',
    )
    wire = serialize_http_response(resp)
    print(repr(wire))
