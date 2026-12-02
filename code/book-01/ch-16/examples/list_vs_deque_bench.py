"""Compare draining a Python list with pop(0) vs. deque with popleft()."""

from __future__ import annotations

from collections import deque
from time import perf_counter


def drain_list_from_front(count: int) -> float:
    """Drain `count` elements using O(n) list.pop(0) -> O(n^2) total."""
    items = list(range(count))
    start = perf_counter()
    while items:
        items.pop(0)
    return perf_counter() - start


def drain_deque_from_front(count: int) -> float:
    """Drain `count` elements using O(1) deque.popleft() -> O(n) total."""
    items = deque(range(count))
    start = perf_counter()
    while items:
        items.popleft()
    return perf_counter() - start


def main() -> None:
    for size in (5_000, 20_000, 40_000):
        t_list = drain_list_from_front(size) * 1000
        t_deque = drain_deque_from_front(size) * 1000
        ratio = t_list / max(t_deque, 1e-9)
        print(
            f"n={size:>6,}: list.pop(0)={t_list:7.2f} ms | "
            f"deque.popleft()={t_deque:5.2f} ms ({ratio:5.1f}x slower)"
        )


if __name__ == "__main__":
    main()
