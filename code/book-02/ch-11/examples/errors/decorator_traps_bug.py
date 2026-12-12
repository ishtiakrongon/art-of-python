"""Intentional Debugging Lab: missing @wraps and recursive wrapper bug."""

from __future__ import annotations

from collections.abc import Callable


# --- Bug 1: Forgetting @functools.wraps clobbers function metadata ---
def bad_logger(fn: Callable[[int], int]) -> Callable[[int], int]:
    def wrapper(value: int) -> int:
        return fn(value)

    return wrapper


@bad_logger
def double_points(points: int) -> int:
    """Double a loyalty member's stay points."""
    return points * 2


def trigger_missing_wraps_bug() -> None:
    if double_points.__name__ != "double_points":
        raise AssertionError(
            "Metadata clobbered! Expected __name__='double_points', "
            f"got {double_points.__name__!r} and __doc__={double_points.__doc__!r}"
        )


# --- Bug 2: Calling self instead of self._wrapped causes RecursionError ---
class BrokenTaxDecorator:
    def __init__(self, wrapped: object) -> None:
        self._wrapped = wrapped

    def price(self, item: str) -> int:
        # BUG: calls self.price(item) instead of self._wrapped.price(item)!
        return self.price(item) + 100


def trigger_recursion_bug() -> int:
    broken = BrokenTaxDecorator(wrapped=object())
    return broken.price("SUITE")
