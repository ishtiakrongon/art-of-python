"""Eager list O(n) RAM vs. lazy generator streaming O(1) auxiliary RAM."""

from collections.abc import Iterable, Iterator


def eager_positive_squares(numbers: Iterable[int]) -> int:
    """Eager: builds two full intermediate lists in RAM -> O(n) space."""
    positives = [n for n in numbers if n > 0]
    squares = [n * n for n in positives]
    return sum(squares)


def lazy_positives(numbers: Iterable[int]) -> Iterator[int]:
    for n in numbers:
        if n > 0:
            yield n


def lazy_squares(numbers: Iterable[int]) -> Iterator[int]:
    for n in numbers:
        yield n * n


def lazy_positive_squares(numbers: Iterable[int]) -> int:
    """Lazy: pulls one integer through the pipeline at a time -> O(1) RAM!"""
    stream = lazy_squares(lazy_positives(numbers))
    return sum(stream)


if __name__ == "__main__":
    sample = [-3, 2, -1, 4, 5]
    print("Eager result:", eager_positive_squares(sample))
    print("Lazy result: ", lazy_positive_squares(sample))
