"""RFC 7396 JSON Merge Patch applied cleanly to Python dicts."""

from __future__ import annotations

from typing import Any


def apply_merge_patch(
    target: dict[str, Any], patch: dict[str, Any]
) -> dict[str, Any]:
    """Return a new dict applying RFC 7396 merge-patch rules.

    - Omitted keys in `patch` stay untouched in `target`.
    - Keys mapped to `None` (`null` in JSON) are deleted from `target`.
    - Nested dicts are merged recursively; arrays replace whole values.
    """
    result: dict[str, Any] = dict(target)
    for key, value in patch.items():
        if value is None:
            result.pop(key, None)
        elif isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = apply_merge_patch(result[key], value)
        else:
            result[key] = value
    return result


if __name__ == "__main__":
    room = {
        "id": "rm-301",
        "floor": 3,
        "nightly_rate_yen": 14000,
        "notes": "Corner tatami suite",
        "amenities": {"wifi": True, "balcony": False},
    }
    patch = {
        "nightly_rate_yen": 15500,
        "notes": None,
        "amenities": {"balcony": True},
    }
    updated = apply_merge_patch(room, patch)
    print(updated)
