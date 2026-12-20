"""Stateless opaque base64url cursor encoder and strict decoder."""

from __future__ import annotations

import base64
import json
from dataclasses import dataclass


@dataclass(frozen=True)
class CursorPosition:
    sort_value: str | int
    tie_id: str
    direction: str = "desc"


def encode_cursor(pos: CursorPosition) -> str:
    """Serialize cursor position as URL-safe base64 without '=' padding."""
    payload = {
        "v": 1,
        "s": pos.sort_value,
        "id": pos.tie_id,
        "d": pos.direction,
    }
    raw = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def decode_cursor(token: str) -> CursorPosition:
    """Decode and strictly validate an opaque cursor token."""
    if not token or len(token) > 512:
        raise ValueError("Invalid cursor length.")
    padded = token + "=" * (-len(token) % 4)
    try:
        raw = base64.urlsafe_b64decode(padded.encode("ascii"))
        data = json.loads(raw.decode("utf-8"))
    except Exception as exc:
        raise ValueError("Malformed opaque cursor.") from exc

    if not isinstance(data, dict) or data.get("v") != 1:
        raise ValueError("Unsupported cursor version.")
    sort_val = data.get("s")
    tie_id = data.get("id")
    direction = data.get("d")
    if (
        isinstance(sort_val, bool)
        or not isinstance(sort_val, (str, int))
        or not isinstance(tie_id, str)
        or direction not in {"asc", "desc"}
    ):
        raise ValueError("Corrupted cursor fields.")
    return CursorPosition(
        sort_value=sort_val, tie_id=tie_id, direction=direction
    )


if __name__ == "__main__":
    token = encode_cursor(
        CursorPosition("2026-05-04T10:00:00Z", "bk-0004", "desc")
    )
    print("Encoded cursor:", token)
    print("Decoded cursor:", decode_cursor(token))
