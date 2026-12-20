"""Milestone 3: Strong ETag validation & Accept content negotiation."""

from __future__ import annotations

import hashlib
import json


def compute_etag(payload: bytes) -> str:
    """Compute a quoted strong SHA-256 ETag from exact body bytes."""
    digest = hashlib.sha256(payload).hexdigest()[:16]
    return f'"{digest}"'


def etag_matches(if_none_match: str | None, current_etag: str) -> bool:
    """Match RFC 9110 If-None-Match header values including '*' and lists."""
    if not if_none_match:
        return False
    candidates = [tag.strip() for tag in if_none_match.split(",")]
    for tag in candidates:
        cleaned = tag[2:] if tag.startswith("W/") else tag
        if tag == "*" or cleaned == current_etag:
            return True
    return False


def negotiate_media_type(accept_header: str | None) -> str | None:
    """Choose application/json or text/plain, or None for 406."""
    if not accept_header or "*/*" in accept_header:
        return "application/json"
    lowered = accept_header.lower()
    if "application/json" in lowered:
        return "application/json"
    if "text/plain" in lowered:
        return "text/plain"
    return None


def encode_resource(data: dict[str, object], media_type: str) -> bytes:
    """Encode a room record into the negotiated media representation."""
    if media_type == "application/json":
        text = json.dumps(data, sort_keys=True, separators=(",", ":"))
        return text.encode("utf-8")
    lines = [f"{k}={v}" for k, v in sorted(data.items())]
    return ("\n".join(lines) + "\n").encode("utf-8")


if __name__ == "__main__":
    payload = encode_resource(
        {"room": "402", "rate_yen": 18500}, "application/json"
    )
    tag = compute_etag(payload)
    print(f"ETag: {tag} | matched={etag_matches(tag, tag)}")
