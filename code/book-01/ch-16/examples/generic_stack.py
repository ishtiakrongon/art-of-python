"""Generic Stack[T] Abstract Data Type using PEP 695 type parameters."""

from __future__ import annotations


class Stack[T]:
    """Last-In, First-Out (LIFO) collection backed by a private list."""

    def __init__(self) -> None:
        self._items: list[T] = []

    def push(self, item: T) -> None:
        """Place an item on top of the stack in amortized O(1) time."""
        self._items.append(item)

    def pop(self) -> T:
        """Remove and return the top item in O(1) time."""
        if not self._items:
            raise IndexError("Cannot pop from an empty stack.")
        return self._items.pop()

    def peek(self) -> T:
        """Inspect the top item without removing it in O(1) time."""
        if not self._items:
            raise IndexError("Cannot peek at an empty stack.")
        return self._items[-1]

    def clear(self) -> None:
        """Discard all items in O(1) amortized (clears references)."""
        self._items.clear()

    def is_empty(self) -> bool:
        return len(self._items) == 0

    def __len__(self) -> int:
        return len(self._items)

    def __bool__(self) -> bool:
        return bool(self._items)


def main() -> None:
    pages: Stack[str] = Stack()
    pages.push("/lobby")
    pages.push("/rooms/302")
    pages.push("/rooms/302/edit")

    print(f"Depth: {len(pages)}, Current: {pages.peek()}")
    print(f"Back -> {pages.pop()}")
    print(f"Back -> {pages.pop()}")
    print(f"Remaining top: {pages.peek()}")


if __name__ == "__main__":
    main()
