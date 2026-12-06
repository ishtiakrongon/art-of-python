"""Verified reference solutions for Fundamentals 101 — Module 5."""

from __future__ import annotations

from functools import cache


# region: ex3_fixed_bookings
def record_booking(
    guest: str,
    tags: list[str] | None = None,
    *,
    current_count: int = 0,
) -> tuple[dict[str, str | list[str]], int]:
    """Create a booking record with safe defaults and no mutable global."""
    clean_tags = list(tags) if tags is not None else []
    clean_tags.append("confirmed")
    booking: dict[str, str | list[str]] = {
        "guest": guest,
        "tags": clean_tags,
    }
    return booking, current_count + 1


# endregion: ex3_fixed_bookings


# region: ex4_parcel_summary
def summarize_parcels(
    *weights_g: int,
    base_yen: int = 500,
    per_kg_yen: int = 200,
    express: bool = False,
) -> dict[str, int]:
    """Summarize parcel count, weight, billed kg (ceil), and fee in yen."""
    for weight in weights_g:
        if isinstance(weight, bool) or weight <= 0:
            raise ValueError("Every parcel weight must be a positive int.")

    if not weights_g:
        return {"count": 0, "total_g": 0, "billed_kg": 0, "fee_yen": 0}

    total_g = sum(weights_g)
    billed_kg = (total_g + 999) // 1000
    fee_yen = base_yen + billed_kg * per_kg_yen
    if express:
        fee_yen *= 2

    return {
        "count": len(weights_g),
        "total_g": total_g,
        "billed_kg": billed_kg,
        "fee_yen": fee_yen,
    }


# endregion: ex4_parcel_summary


# region: ex5_nested_recursion
type NestedInts = int | list[NestedInts]


def sum_nested_ints(data: NestedInts) -> int:
    """Recursively sum arbitrarily nested lists of integers."""
    if isinstance(data, bool):
        raise TypeError("Booleans are not valid integer weights.")
    if isinstance(data, int):
        return data
    if isinstance(data, list):
        return sum(sum_nested_ints(item) for item in data)
    raise TypeError(f"Unsupported element type: {type(data).__name__}")


def max_nesting_depth(data: NestedInts) -> int:
    """Return max list nesting depth (0 for a scalar int, 1 for [1, 2])."""
    if isinstance(data, bool):
        raise TypeError("Booleans are not valid integer weights.")
    if isinstance(data, int):
        return 0
    if not data:
        return 1
    return 1 + max(max_nesting_depth(item) for item in data)


# endregion: ex5_nested_recursion


# region: ex6_fibonacci
def fibonacci_iter(n: int) -> int:
    """Compute F(n) in O(n) time and O(1) auxiliary space."""
    if isinstance(n, bool) or n < 0:
        raise ValueError("n must be a non-negative integer.")
    prev, curr = 0, 1
    for _ in range(n):
        prev, curr = curr, prev + curr
    return prev


@cache
def _fib_cached(n: int) -> int:
    if n <= 1:
        return n
    return _fib_cached(n - 1) + _fib_cached(n - 2)


def fibonacci_recursive(n: int) -> int:
    """Compute F(n) with memoized recursion after input validation."""
    if isinstance(n, bool) or n < 0:
        raise ValueError("n must be a non-negative integer.")
    return _fib_cached(n)


# endregion: ex6_fibonacci
