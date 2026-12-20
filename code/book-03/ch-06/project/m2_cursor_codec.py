"""Milestone 2: Opaque base64url cursor codec bound to sort order."""

from __future__ import annotations

import base64
import json
from dataclasses import dataclass


class InvalidCursorError(ValueError):
    """Raised when a client supplies a malformed or mismatched cursor."""


@dataclass(frozen=True)
class KeysetCursor:
    sort_field: str
    sort_dir: str
    sort_value: str | int
    tie_id: str


def encode_keyset_cursor(cursor: KeysetCursor) -> str:
    """Encode keyset anchor into a compact URL-safe base64 string."""
    payload = {
        "v": 1,
        "f": cursor.sort_field,
        "d": cursor.sort_dir,
        "val": cursor.sort_value,
        "id": cursor.tie_id,
    }
    raw = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def decode_keyset_cursor(
    token: str, *, expected_field: str, expected_dir: str
) -> KeysetCursor:
    """Decode cursor and verify it matches the current query's sort order."""
    if not token or len(token) > 512:
        raise InvalidCursorError("Cursor token length is invalid.")
    padded = token + "=" * (-len(token) % 4)
    try:
        raw = base64.urlsafe_b64decode(padded.encode("ascii"))
        data = json.loads(raw.decode("utf-8"))
    except Exception as exc:
        raise InvalidCursorError("Cursor token is corrupted.") from exc

    if not isinstance(data, dict) or data.get("v") != 1:
        raise InvalidCursorError("Unsupported cursor schema.")

    field = data.get("f")
    direction = data.get("d")
    sort_value = data.get("val")
    tie_id = data.get("id")

    if not isinstance(field, str) or not isinstance(direction, str):
        raise InvalidCursorError("Cursor sort metadata must be strings.")
    if field != expected_field or direction != expected_dir:
        raise InvalidCursorError(
            "Cursor sort order does not match current query."
        )
    if (
        isinstance(sort_value, bool)
        or not isinstance(sort_value, (str, int))
        or not isinstance(tie_id, str)
        or not tie_id
    ):
        raise InvalidCursorError("Cursor anchor fields are invalid.")

    return KeysetCursor(
        sort_field=field,
        sort_dir=direction,
        sort_value=sort_value,
        tie_id=tie_id,
    )
