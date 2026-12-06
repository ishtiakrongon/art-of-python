"""Verified examples for Fundamentals 101 — Module 1.

Topics: name binding, scalar types, arithmetic & precedence,
strings, f-string specifiers, and starter type hints.
"""

from __future__ import annotations

# region: name-binding
room_rate = 12_000
weekend_rate = room_rate  # Both names point to the same int object
room_rate = 14_000  # Rebinding room_rate does NOT alter weekend_rate

same_object = room_rate is weekend_rate  # False
# endregion: name-binding

# region: scalar-types
nights: int = 3
tax_rate: float = 0.10
guest_name: str = "Hana Sato"
is_vip: bool = True
promo_code: str | None = None

# Underscores improve readability without changing the integer value
annual_budget: int = 1_250_000
# endregion: scalar-types

# region: gotchas
# bool is a subclass of int: True == 1 and False == 0
bool_is_int = isinstance(True, int)  # True
checked_in_count = True + True + False  # 2

# Binary floating-point cannot represent 0.1 or 0.2 exactly
float_exact = (0.1 + 0.2) == 0.3  # False (0.30000000000000004)
# endregion: gotchas

# region: division-precedence
true_div = 7 / 2  # 3.5  (always returns float)
floor_div = 7 // 2  # 3    (rounds toward -infinity)
remainder = 7 % 2  # 1    (a == (a // b) * b + a % b)

# Watch negative floor division: -3.5 floors down to -4, not -3!
neg_floor = -7 // 2  # -4
neg_mod = -7 % 2  # 1   ((-4) * 2 + 1 == -7)

# Exponentiation (**) is right-associative
power_chain = 2**3**2  # 2 ** (3 ** 2) == 512
# endregion: division-precedence

# region: strings-fstrings
raw_guest = "  kenji mori  "
clean_guest = raw_guest.strip().title()  # Original raw_guest stays unchanged

total_yen = 48_500
occupancy = 0.875
room_code = "B-402"

currency_line = f"{clean_guest}: ¥{total_yen:,}"
percent_line = f"Occupancy: {occupancy:.1%}"
aligned_line = f"[{room_code:>8}]"
# endregion: strings-fstrings

if __name__ == "__main__":
    print(f"{room_rate=}, {weekend_rate=}, {same_object=}")
    print(f"{bool_is_int=}, {checked_in_count=}, {float_exact=}")
    print(f"{true_div=}, {floor_div=}, {neg_floor=}, {neg_mod=}")
    print(currency_line, "|", percent_line, "|", aligned_line)
