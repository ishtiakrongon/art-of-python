"""Milestone 1: Generic Stack[T] ADT with LIFO invariants."""

from __future__ import annotations


class Stack[T]:
    """Typed LIFO stack encapsulating a private dynamic array."""

    def __init__(self) -> None:
        self._items: list[T] = []

    def push(self, item: T) -> None:
        self._items.append(item)

    def pop(self) -> T:
        if not self._items:
            raise IndexError("Stack is empty.")
        return self._items.pop()

    def peek(self) -> T:
        if not self._items:
            raise IndexError("Stack is empty.")
        return self._items[-1]

    def clear(self) -> None:
        self._items.clear()

    def is_empty(self) -> bool:
        return not self._items

    def __len__(self) -> int:
        return len(self._items)


def main() -> None:
    history: Stack[str] = Stack()
    history.push("Draft v1")
    history.push("Draft v2")
    print(f"Top: {history.peek()} | Size: {len(history)}")
    print(f"Popped: {history.pop()} | Now top: {history.peek()}")


if __name__ == "__main__":
    main()
