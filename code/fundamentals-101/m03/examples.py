"""Verified examples for Fundamentals 101 — Module 3.

Topics: lists vs tuples, indexing & slicing, sort() vs sorted(),
tuple unpacking & starred targets, list comprehensions, and shallow copies.
"""

from __future__ import annotations

# region: indexing-slicing
floors = ["B1", "1F", "2F", "3F", "4F", "RF"]

top_floor = floors[-1]  # "RF" (last element)
guest_floors = floors[1:5]  # ["1F", "2F", "3F", "4F"] (stop is exclusive)
even_positions = floors[::2]  # ["B1", "2F", "4F"]
reversed_floors = floors[::-1]  # New reversed list; original untouched
# endregion: indexing-slicing

# region: sort-vs-sorted
prices = [14_000, 9_500, 18_200, 11_000]

# sorted() returns a NEW list and leaves `prices` intact
ascending = sorted(prices)

# .sort() mutates IN PLACE and returns None
working = prices.copy()
working.sort(reverse=True)
# endregion: sort-vs-sorted

# region: unpacking-tuples
# Trailing comma creates a 1-element tuple; (42) is just the int 42
single_item: tuple[int] = (42,)

log_entry = ("2026-05-01", "WARN", "retry", "timeout", "db-primary")
date, level, *details, service = log_entry
# date == "2026-05-01", level == "WARN"
# details == ["retry", "timeout"], service == "db-primary"
# endregion: unpacking-tuples

# region: comprehensions-copies
raw_scores = [45, 82, 91, 58, 76]
passing_bonus = [s + 5 for s in raw_scores if s >= 60]

# Safe 2D grid: each inner list is a distinct object in memory
grid = [[0] * 3 for _ in range(2)]
grid[0][1] = 9  # Only row 0 changes; row 1 stays [0, 0, 0]
# endregion: comprehensions-copies

if __name__ == "__main__":
    print(f"{top_floor=}, {guest_floors=}, {reversed_floors=}")
    print(f"{prices=}, {ascending=}, {working=}")
    print(f"{date=}, {level=}, {details=}, {service=}")
    print(f"{passing_bonus=}, {grid=}")
