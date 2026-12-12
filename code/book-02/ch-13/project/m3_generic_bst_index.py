"""Milestone 3: Typed generic BinarySearchTree with iterative traversal."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any, Protocol


class Comparable(Protocol):
    def __lt__(self, other: Any, /) -> bool: ...
    def __gt__(self, other: Any, /) -> bool: ...


@dataclass(slots=True)
class _BstNode[K: Comparable, V]:
    key: K
    value: V
    left: _BstNode[K, V] | None = None
    right: _BstNode[K, V] | None = None


class BinarySearchTree[K: Comparable, V]:
    """Generic BST supporting O(h) lookup and safe iterative traversal."""

    def __init__(self) -> None:
        self._root: _BstNode[K, V] | None = None
        self._size = 0

    def __len__(self) -> int:
        return self._size

    def insert(self, key: K, value: V) -> None:
        if self._root is None:
            self._root = _BstNode(key, value)
            self._size = 1
            return

        curr = self._root
        while True:
            if key < curr.key:
                if curr.left is None:
                    curr.left = _BstNode(key, value)
                    self._size += 1
                    return
                curr = curr.left
            elif key > curr.key:
                if curr.right is None:
                    curr.right = _BstNode(key, value)
                    self._size += 1
                    return
                curr = curr.right
            else:
                curr.value = value
                return

    def get(self, key: K) -> V | None:
        curr = self._root
        while curr is not None:
            if key < curr.key:
                curr = curr.left
            elif key > curr.key:
                curr = curr.right
            else:
                return curr.value
        return None

    def inorder_recursive(self) -> Iterator[tuple[K, V]]:
        def _walk(node: _BstNode[K, V] | None) -> Iterator[tuple[K, V]]:
            if node is None:
                return
            yield from _walk(node.left)
            yield (node.key, node.value)
            yield from _walk(node.right)

        return _walk(self._root)

    def inorder_iterative(self) -> Iterator[tuple[K, V]]:
        stack: list[_BstNode[K, V]] = []
        curr = self._root
        while curr is not None or stack:
            while curr is not None:
                stack.append(curr)
                curr = curr.left
            curr = stack.pop()
            yield (curr.key, curr.value)
            curr = curr.right

    def __iter__(self) -> Iterator[tuple[K, V]]:
        return self.inorder_iterative()


def main() -> None:
    index: BinarySearchTree[int, str] = BinarySearchTree()
    for emp_id, name in [(105, "Yuki"), (101, "Ren"), (103, "Aoi")]:
        index.insert(emp_id, name)
    print("Sorted entries:", list(index))
    print("Lookup 103:", index.get(103))


if __name__ == "__main__":
    main()
