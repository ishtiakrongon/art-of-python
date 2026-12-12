"""Binary Search Tree: recursive vs. iterative explicit-stack in-order."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass


@dataclass(slots=True)
class Node:
    key: int
    left: Node | None = None
    right: Node | None = None


def insert(root: Node | None, key: int) -> Node:
    if root is None:
        return Node(key)
    curr = root
    while True:
        if key < curr.key:
            if curr.left is None:
                curr.left = Node(key)
                return root
            curr = curr.left
        elif key > curr.key:
            if curr.right is None:
                curr.right = Node(key)
                return root
            curr = curr.right
        else:
            return root


def inorder_recursive(node: Node | None) -> Iterator[int]:
    if node is None:
        return
    yield from inorder_recursive(node.left)
    yield node.key
    yield from inorder_recursive(node.right)


def inorder_iterative(root: Node | None) -> Iterator[int]:
    stack: list[Node] = []
    curr = root
    while curr is not None or stack:
        while curr is not None:
            stack.append(curr)
            curr = curr.left
        curr = stack.pop()
        yield curr.key
        curr = curr.right


def main() -> None:
    root: Node | None = None
    for value in (40, 20, 60, 10, 30, 50, 70):
        root = insert(root, value)
    print("Recursive:", list(inorder_recursive(root)))
    print("Iterative:", list(inorder_iterative(root)))


if __name__ == "__main__":
    main()
