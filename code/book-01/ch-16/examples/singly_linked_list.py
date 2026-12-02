"""Educational SinglyLinkedList[T] showing pointer rewiring with __slots__."""

from __future__ import annotations

from collections.abc import Iterator


class Node[T]:
    """Single node storing a value and an optional reference to the next."""

    __slots__ = ("value", "next")

    def __init__(self, value: T, next_node: Node[T] | None = None) -> None:
        self.value = value
        self.next = next_node


class SinglyLinkedList[T]:
    """Minimal head-referenced singly linked list with O(1) front ops."""

    def __init__(self) -> None:
        self._head: Node[T] | None = None
        self._size = 0

    def prepend(self, value: T) -> None:
        """Insert a new node at the head in strict O(1) time."""
        self._head = Node(value, self._head)
        self._size += 1

    def pop_front(self) -> T:
        """Remove and return the head value in strict O(1) time."""
        if self._head is None:
            raise IndexError("Cannot pop from an empty linked list.")
        value = self._head.value
        self._head = self._head.next
        self._size -= 1
        return value

    def contains(self, target: T) -> bool:
        """Linear O(n) traversal searching for target."""
        current = self._head
        while current is not None:
            if current.value == target:
                return True
            current = current.next
        return False

    def __len__(self) -> int:
        return self._size

    def __iter__(self) -> Iterator[T]:
        current = self._head
        while current is not None:
            yield current.value
            current = current.next


def main() -> None:
    chain: SinglyLinkedList[str] = SinglyLinkedList()
    chain.prepend("Inspect")
    chain.prepend("Clean")
    chain.prepend("Assign")
    print("Nodes:", " -> ".join(chain))
    print("Popped head:", chain.pop_front())
    print("Remaining:", list(chain))


if __name__ == "__main__":
    main()
