"""Comparing __dict__-backed instances against compact __slots__ instances."""

import sys


class StandardPoint:
    def __init__(self, x: int, y: int) -> None:
        self.x = x
        self.y = y


class SlottedPoint:
    __slots__ = ("x", "y")

    def __init__(self, x: int, y: int) -> None:
        self.x = x
        self.y = y


def compare_footprints() -> tuple[int, int]:
    std = StandardPoint(10, 20)
    slt = SlottedPoint(10, 20)
    std_bytes = sys.getsizeof(std) + sys.getsizeof(std.__dict__)
    slt_bytes = sys.getsizeof(slt)
    return std_bytes, slt_bytes


if __name__ == "__main__":
    std_b, slt_b = compare_footprints()
    print(f"StandardPoint (obj + __dict__): {std_b} bytes")
    print(f"SlottedPoint  (fixed slots):    {slt_b} bytes")
    print("Slotted has __dict__?", hasattr(SlottedPoint(1, 2), "__dict__"))
