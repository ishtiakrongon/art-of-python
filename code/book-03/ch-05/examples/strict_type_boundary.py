"""Strict runtime boundary validators avoiding Python's bool-is-int trap."""

from __future__ import annotations

from datetime import date


def parse_strict_int(value: object, *, min_value: int, max_value: int) -> int:
    """Accept ONLY true ints within bounds; reject bools, floats, strings."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(
            "Must be an integer (booleans and strings rejected)."
        )
    if value < min_value or value > max_value:
        raise ValueError(
            f"Must be between {min_value} and {max_value} inclusive."
        )
    return value


def parse_iso_date(value: object) -> date:
    """Accept ONLY strict YYYY-MM-DD strings."""
    if not isinstance(value, str) or len(value) != 10:
        raise ValueError("Must be an ISO-8601 date string (YYYY-MM-DD).")
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError("Invalid calendar date.") from exc


if __name__ == "__main__":
    print("isinstance(True, int) ->", isinstance(True, int))
    print(
        "parse_strict_int(3) ->",
        parse_strict_int(3, min_value=1, max_value=30),
    )
    for bad in (True, "3", 3.0):
        try:
            parse_strict_int(bad, min_value=1, max_value=30)
        except ValueError as err:
            print(f"Rejected {bad!r}: {err}")
