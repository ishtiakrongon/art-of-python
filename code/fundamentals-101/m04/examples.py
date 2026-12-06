"""Verified examples for Fundamentals 101 — Module 4.

Topics: dict .get()/.setdefault(), .items()/.keys()/.values(),
dict & set comprehensions, set algebra (|, &, -, ^), O(1) vs O(n) lookup,
and nested list-of-dicts / dict-of-lists structures.
"""

from __future__ import annotations

# region: dict-access
rates = {"standard": 12_000, "deluxe": 18_500}

# .get() avoids KeyError when a key may be absent
suite_rate = rates.get("suite", 25_000)

# Merge with | (returns a NEW dict; right-hand keys win on conflict)
seasonal = rates | {"deluxe": 21_000, "suite": 32_000}
# endregion: dict-access

# region: dict-comprehensions
stock = {"towels": 42, "slippers": 8, "tea_bags": 120, "robes": 5}

labels = [f"{item}={qty}" for item, qty in stock.items()]
low_stock = {item: qty for item, qty in stock.items() if qty < 15}
# endregion: dict-comprehensions

# region: set-algebra
# Always use set() for an empty set; {} creates an empty dict!
morning_shift = {"Hana", "Kenji", "Aoi"}
evening_shift = {"Aoi", "Ren", "Yuki"}

all_staff = morning_shift | evening_shift  # Union
double_shift = morning_shift & evening_shift  # Intersection
morning_only = morning_shift - evening_shift  # Difference
single_shift = morning_shift ^ evening_shift  # Symmetric diff
# endregion: set-algebra

# region: nested-data
# List of dicts -> grouped dict of lists
tickets = [
    {"id": "T-01", "room": "204", "priority": "high"},
    {"id": "T-02", "room": "305", "priority": "low"},
    {"id": "T-03", "room": "204", "priority": "high"},
]

by_room: dict[str, list[str]] = {}
for ticket in tickets:
    by_room.setdefault(ticket["room"], []).append(ticket["id"])

# Use a set for O(1) average membership checks inside loops
vip_rooms = {"204", "501", "502"}
vip_tickets = [t["id"] for t in tickets if t["room"] in vip_rooms]
# endregion: nested-data

if __name__ == "__main__":
    print(f"{suite_rate=}, {seasonal=}")
    print(f"{labels=}, {low_stock=}")
    print(f"{double_shift=}, {morning_only=}")
    print(f"{by_room=}, {vip_tickets=}")
