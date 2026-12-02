"""Generic Queue[T] Abstract Data Type backed by collections.deque."""

from __future__ import annotations

from collections import deque


class Queue[T]:
    """First-In, First-Out (FIFO) collection with O(1) ends."""

    def __init__(self) -> None:
        self._items: deque[T] = deque()

    def enqueue(self, item: T) -> None:
        """Append an item to the back of the queue in O(1) time."""
        self._items.append(item)

    def dequeue(self) -> T:
        """Remove and return the front item in O(1) time."""
        if not self._items:
            raise IndexError("Cannot dequeue from an empty queue.")
        return self._items.popleft()

    def peek(self) -> T:
        """Inspect the front item without removing it in O(1) time."""
        if not self._items:
            raise IndexError("Cannot peek at an empty queue.")
        return self._items[0]

    def is_empty(self) -> bool:
        return len(self._items) == 0

    def __len__(self) -> int:
        return len(self._items)

    def __bool__(self) -> bool:
        return bool(self._items)


def main() -> None:
    tickets: Queue[str] = Queue()
    tickets.enqueue("Room 201: Extra towels")
    tickets.enqueue("Room 405: Late checkout")
    tickets.enqueue("Room 108: Airport taxi")

    print(f"Next up: {tickets.peek()} ({len(tickets)} waiting)")
    while tickets:
        print(f"Serving -> {tickets.dequeue()}")


if __name__ == "__main__":
    main()
