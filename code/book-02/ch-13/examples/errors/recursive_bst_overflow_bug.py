"""Intentional Debugging Lab: recursive traversal crashes on skewed BST."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class SkewNode:
    key: int
    left: SkewNode | None = None
    right: SkewNode | None = None


def build_right_skewed_bst(count: int) -> SkewNode:
    # Inserting sorted keys 0, 1, 2, ... builds a linked list of height N!
    root = SkewNode(0)
    curr = root
    for key in range(1, count):
        curr.right = SkewNode(key)
        curr = curr.right
    return root


def collect_recursive(node: SkewNode | None, out: list[int]) -> None:
    if node is None:
        return
    collect_recursive(node.left, out)
    out.append(node.key)
    collect_recursive(node.right, out)


def trigger_bug(depth: int = 1_500) -> list[int]:
    # Python's default recursion limit is ~1000 frames -> RecursionError!
    skewed_root = build_right_skewed_bst(depth)
    result: list[int] = []
    collect_recursive(skewed_root, result)
    return result
