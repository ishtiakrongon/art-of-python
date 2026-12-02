"""Debugging Lab (Intentional Bugs): exhausted generator & leaking @contextmanager."""

from collections.abc import Iterator
from contextlib import contextmanager


def trigger_exhausted_generator_bug() -> tuple[int, int]:
    """BUG: iterating a generator twice silently returns 0 on the second pass."""
    prices = (p for p in [10, 20, 30])
    first_total = sum(prices)
    second_total = sum(prices)  # Silently 0 — generator is already empty!
    return first_total, second_total


def trigger_exhausted_next_bug() -> int:
    """Calling next() after exhaustion raises StopIteration."""
    gen = (n for n in [1])
    _ = next(gen)
    return next(gen)  # Raises StopIteration!


class FakeLock:
    def __init__(self) -> None:
        self.locked = False


@contextmanager
def broken_lock(lock: FakeLock) -> Iterator[FakeLock]:
    """BUG: forgot try/finally around yield — exceptions leak the lock!"""
    lock.locked = True
    yield lock
    lock.locked = False  # Skipped whenever the `with` body raises!


def trigger_leaked_resource_bug() -> FakeLock:
    lock = FakeLock()
    try:
        with broken_lock(lock):
            raise RuntimeError("Crash mid-transaction!")
    except RuntimeError:
        pass
    return lock  # lock.locked is STILL True (resource leak)!
