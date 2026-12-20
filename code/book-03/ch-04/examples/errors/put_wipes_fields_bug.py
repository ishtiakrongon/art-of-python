"""Intentional bug: sending a partial payload to PUT silently wipes fields."""

from __future__ import annotations

from typing import Any


def handle_put_room(
    store: dict[str, dict[str, Any]],
    room_id: str,
    payload: dict[str, Any],
) -> dict[str, Any]:
    """HTTP PUT replaces the entire representation with incoming fields."""
    replaced = {
        "id": room_id,
        "name": payload.get("name", ""),
        "floor": payload.get("floor", 0),
        "nightly_rate_yen": payload.get("nightly_rate_yen", 0),
        "notes": payload.get("notes"),
    }
    store[room_id] = replaced
    return replaced


def trigger_bug() -> None:
    """Client sends a PATCH-style partial body to a PUT endpoint."""
    store = {
        "rm-301": {
            "id": "rm-301",
            "name": "Sakura Suite",
            "floor": 3,
            "nightly_rate_yen": 14000,
            "notes": "Mountain view",
        }
    }

    # Client meant to raise the rate only, but called PUT with 1 field!
    updated = handle_put_room(store, "rm-301", {"nightly_rate_yen": 16000})

    if updated["name"] != "Sakura Suite" or updated["floor"] != 3:
        raise AssertionError(
            "PUT silently wiped omitted fields! "
            f"Got name={updated['name']!r}, floor={updated['floor']!r}, "
            f"notes={updated['notes']!r}"
        )


if __name__ == "__main__":
    trigger_bug()
