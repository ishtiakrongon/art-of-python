"""Module 5 examples: functions, defaults, *args, scope, and recursion."""

from __future__ import annotations

import math
import sys
from statistics import mean

# region: params_and_returns
TAX_RATE_PERCENT = 10


def calculate_stay_total(
    nights: int,
    nightly_rate: int,
    *,
    breakfast_yen: int = 0,
) -> int:
    """Compute whole-yen hotel stay total with optional keyword breakfast."""
    if nights <= 0:
        raise ValueError("nights must be positive.")
    subtotal = nights * (nightly_rate + breakfast_yen)
    tax = (subtotal * TAX_RATE_PERCENT) // 100
    return subtotal + tax


# endregion: params_and_returns


# region: safe_defaults
def add_amenity(
    amenity: str,
    amenities: list[str] | None = None,
) -> list[str]:
    """Append an amenity without sharing a mutable default list."""
    if amenities is None:
        amenities = []
    amenities.append(amenity)
    return amenities


# endregion: safe_defaults


# region: variadic_args
def sum_charges(*amounts: int, discount_yen: int = 0) -> int:
    """Sum an arbitrary number of whole-yen charges minus a discount."""
    total = sum(amounts) - discount_yen
    return max(total, 0)


def format_receipt_header(title: str, **fields: str) -> str:
    """Format a receipt header from arbitrary keyword metadata."""
    lines = [f"=== {title} ==="]
    for key, value in fields.items():
        lines.append(f"{key}: {value}")
    return "\n".join(lines)


# endregion: variadic_args


# region: legb_scope
SERVICE_FEE_YEN = 300  # Global (module) scope


def make_price_label(base_yen: int) -> str:
    """Demonstrate Local -> Enclosing -> Global -> Built-in (LEGB) lookup."""
    currency = "¥"  # Enclosing scope for inner helper

    def format_amount(total_yen: int) -> str:
        # total_yen -> Local, currency -> Enclosing,
        # str/format -> Built-in
        return f"{currency}{total_yen:,}"

    # SERVICE_FEE_YEN -> Global (read-only constant)
    grand_total = base_yen + SERVICE_FEE_YEN
    return format_amount(grand_total)


# endregion: legb_scope


# region: module_imports
def circle_summary(radii: list[float]) -> dict[str, float]:
    """Use explicit standard-library imports instead of wildcard imports."""
    if not radii:
        raise ValueError("radii must not be empty.")
    areas = [math.pi * (r**2) for r in radii]
    return {
        "count": float(len(areas)),
        "mean_area": round(mean(areas), 2),
        "max_area": round(max(areas), 2),
    }


# endregion: module_imports


# region: recursion_vs_iteration
def factorial_recursive(n: int) -> int:
    """Compute n! recursively with an explicit base case."""
    if n < 0:
        raise ValueError("n must be non-negative.")
    if n <= 1:  # Base case: stops recursion
        return 1
    return n * factorial_recursive(n - 1)  # Shrinks n toward base case


def factorial_iterative(n: int) -> int:
    """Compute n! iteratively using O(1) stack frames."""
    if n < 0:
        raise ValueError("n must be non-negative.")
    result = 1
    for step in range(2, n + 1):
        result *= step
    return result


# endregion: recursion_vs_iteration


if __name__ == "__main__":
    stay = calculate_stay_total(3, 12_000, breakfast_yen=1_500)
    print(f"Stay total: ¥{stay:,}")

    first = add_amenity("Wi-Fi")
    second = add_amenity("Late Checkout")
    print("Amenities:", first, second)

    print("Charges:", sum_charges(1_200, 800, 500, discount_yen=300))
    print(format_receipt_header("Check-In", guest="Hana", room="402"))
    print("Label:", make_price_label(9_500))
    print("Circles:", circle_summary([1.0, 2.0, 3.0]))
    print("5! recursive:", factorial_recursive(5))
    print("5! iterative:", factorial_iterative(5))
    print("Recursion limit:", sys.getrecursionlimit())
