"""Anti-pattern: duplicated search pipelines drifting out of sync."""

from __future__ import annotations


def run_isbn_lookup(isbns: list[str], target: str) -> str:
    """Pipeline A remembers to verify sorted order before searching."""
    if isbns != sorted(isbns):
        raise ValueError("ISBN catalog must be sorted.")
    low, high = 0, len(isbns) - 1
    while low <= high:
        mid = (low + high) // 2
        if isbns[mid] == target:
            return f"ISBN {target}: found at shelf index {mid}"
        if isbns[mid] < target:
            low = mid + 1
        else:
            high = mid - 1
    return f"ISBN {target}: not found"


def run_price_lookup(prices: list[int], target: int) -> str:
    """Pipeline B copy-pasted the loop—and FORGOT the sorted check!"""
    low, high = 0, len(prices) - 1
    while low <= high:
        mid = (low + high) // 2
        if prices[mid] == target:
            return f"Price ¥{target:,}: found at index {mid}"
        if prices[mid] < target:
            low = mid + 1
        else:
            high = mid - 1
    return f"Price ¥{target:,}: not found"


if __name__ == "__main__":
    print(run_isbn_lookup(["978-01", "978-04", "978-09"], "978-04"))
    # Unsorted input: 3200 is at index 0, but mid=1500 sends search RIGHT!
    print(run_price_lookup([3200, 1500, 2400], 3200))
