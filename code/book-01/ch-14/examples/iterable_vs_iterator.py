"""Iterable (reusable via __iter__) vs. Iterator (one-shot via __next__)."""

from collections.abc import Iterator


class CountdownIterator:
    """One-shot Iterator: implements __iter__ (returning self) & __next__."""

    def __init__(self, start: int) -> None:
        self._current = start

    def __iter__(self) -> Iterator[int]:
        return self

    def __next__(self) -> int:
        if self._current <= 0:
            raise StopIteration
        value = self._current
        self._current -= 1
        return value


class FloorRange:
    """Reusable Iterable: every __iter__ call returns a fresh iterator."""

    def __init__(self, low: int, high: int) -> None:
        self._low = low
        self._high = high

    def __iter__(self) -> Iterator[int]:
        current = self._low
        while current <= self._high:
            yield current
            current += 1


if __name__ == "__main__":
    floors = FloorRange(1, 3)
    print("Pass 1 (Iterable):", list(floors))
    print("Pass 2 (Iterable):", list(floors))  # Reusable!

    cd = CountdownIterator(3)
    print("Pass 1 (Iterator):", list(cd))
    print("Pass 2 (Iterator):", list(cd))  # Exhausted -> []!
