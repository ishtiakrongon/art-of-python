"""Verified examples for Fundamentals 101 — Module 2.

Topics: if/elif/else, truthiness, chained comparisons, structural
match/case, for/range/enumerate/zip, while loops, and break/continue.
"""

from __future__ import annotations


# region: truthiness-chained
def grade_band(score: int, bonus: int | None = None) -> str:
    """Classify an exam score using chained comparisons and None check."""
    # Use `is not None` so an explicit bonus of 0 is NOT treated as missing
    effective = score + bonus if bonus is not None else score

    if not (0 <= effective <= 100):
        return "INVALID"
    if effective >= 90:
        return "A"
    if effective >= 75:
        return "B"
    if effective >= 60:
        return "C"
    return "D"


# endregion: truthiness-chained


# region: match-case
def describe_http_status(code: int) -> str:
    """Route HTTP status codes with structural pattern matching."""
    match code:
        case 200 | 201 | 204:
            return "success"
        case 401 | 403:
            return "auth-error"
        case 404:
            return "not-found"
        case c if 500 <= c <= 599:
            return "server-error"
        case _:
            return "other"


# endregion: match-case


# region: for-enumerate-zip
def format_roster(names: list[str], rooms: list[int]) -> list[str]:
    """Pair staff names with room numbers safely using zip(strict=True)."""
    lines: list[str] = []
    # strict=True raises ValueError instead of silently dropping extras
    pairs = zip(names, rooms, strict=True)
    for index, (name, room) in enumerate(pairs, start=1):
        lines.append(f"{index}. {name} -> Room {room}")
    return lines


# endregion: for-enumerate-zip


# region: while-break-else
def find_first_over_budget(amounts: list[int], limit: int) -> int | None:
    """Return the first index exceeding limit, or None if all stay under."""
    idx = 0
    while idx < len(amounts):
        if amounts[idx] < 0:
            idx += 1  # Advance BEFORE continue to prevent an infinite loop
            continue
        if amounts[idx] > limit:
            break
        idx += 1
    else:
        # Runs ONLY when the while condition turns False without hitting break
        return None
    return idx


# endregion: while-break-else


if __name__ == "__main__":
    print("Band:", grade_band(88, bonus=0))
    print("HTTP:", describe_http_status(503))
    print("Roster:", format_roster(["Hana", "Kenji"], [201, 305]))
    print("Budget:", find_first_over_budget([400, -10, 950, 1200], 900))
