"""Strong ETag hashing and conditional 304 Not Modified validation."""

from __future__ import annotations

import hashlib


def make_strong_etag(payload: bytes) -> str:
    """Build a quoted SHA-256 strong ETag from representation bytes."""
    digest = hashlib.sha256(payload).hexdigest()[:16]
    return f'"{digest}"'


def conditional_get(
    payload: bytes,
    if_none_match: str | None = None,
) -> tuple[int, dict[str, str], bytes]:
    """Return 304 with empty body when client ETag matches current state."""
    etag = make_strong_etag(payload)
    headers = {
        "ETag": etag,
        "Cache-Control": "public, max-age=60, must-revalidate",
    }
    if if_none_match is not None:
        tags = {tag.strip() for tag in if_none_match.split(",")}
        if "*" in tags or etag in tags:
            return 304, headers, b""
    headers["Content-Type"] = "application/json"
    headers["Content-Length"] = str(len(payload))
    return 200, headers, payload


if __name__ == "__main__":
    body = b'{"room":"402","rate_yen":18500}'
    status1, hdrs1, data1 = conditional_get(body)
    print(f"1st GET -> {status1} ({len(data1)} bytes) ETag={hdrs1['ETag']}")

    status2, hdrs2, data2 = conditional_get(body, if_none_match=hdrs1["ETag"])
    print(f"2nd GET -> {status2} ({len(data2)} bytes) ETag={hdrs2['ETag']}")
