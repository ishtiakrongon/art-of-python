"""Verified reference solutions for Fundamentals 101 — Module 3."""

from __future__ import annotations


# region: ex3-fixed-bugs
def keep_odd_numbers(nums: list[int]) -> list[int]:
    """Return a new list with even numbers removed (no mutation in loop)."""
    return [n for n in nums if n % 2 != 0]


def make_zero_grid(rows: int, cols: int) -> list[list[int]]:
    """Build an independent rows x cols grid initialized to 0."""
    if rows < 0 or cols < 0:
        raise ValueError("rows and cols must be non-negative.")
    return [[0] * cols for _ in range(rows)]


# endregion: ex3-fixed-bugs


# region: ex4-deduplicate
def deduplicate_preserve_order(items: list[str]) -> list[str]:
    """Keep the first occurrence of each string in original order."""
    seen: set[str] = set()
    unique: list[str] = []
    for item in items:
        if item not in seen:
            seen.add(item)
            unique.append(item)
    return unique


# endregion: ex4-deduplicate


# region: ex5-moving-averages
def moving_averages(readings: list[float], window: int) -> list[float]:
    """Compute contiguous window averages rounded to 2 decimal places."""
    if window <= 0:
        raise ValueError("window must be positive.")
    if window > len(readings):
        return []

    averages: list[float] = []
    window_sum = sum(readings[:window])
    averages.append(round(window_sum / window, 2))

    for idx in range(window, len(readings)):
        window_sum += readings[idx] - readings[idx - window]
        averages.append(round(window_sum / window, 2))
    return averages


# endregion: ex5-moving-averages


# region: ex6-top-k
def top_k_scores(
    entries: list[tuple[str, int]],
    k: int,
) -> list[tuple[str, int]]:
    """Return top k (name, score) pairs: score desc, then name asc."""
    if k < 0:
        raise ValueError("k must be non-negative.")
    if k == 0:
        return []

    ranked = sorted(entries, key=lambda item: (-item[1], item[0]))
    return ranked[:k]


# endregion: ex6-top-k
