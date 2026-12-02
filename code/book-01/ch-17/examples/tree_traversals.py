"""Recursive TreeNode[T] model with pre/post-order DFS and BFS traversals."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field


@dataclass
class TreeNode[T]:
    """General rooted tree node holding a value and child nodes."""

    value: T
    children: list[TreeNode[T]] = field(default_factory=list)

    def add_child(self, child: TreeNode[T]) -> TreeNode[T]:
        self.children.append(child)
        return child


def preorder_dfs[T](root: TreeNode[T]) -> list[T]:
    """Visit parent BEFORE its children (useful for cloning/outlines)."""
    visited: list[T] = [root.value]
    for child in root.children:
        visited.extend(preorder_dfs(child))
    return visited


def postorder_dfs[T](root: TreeNode[T]) -> list[T]:
    """Visit children BEFORE parent (useful for bottom-up rollups/cleanup)."""
    visited: list[T] = []
    for child in root.children:
        visited.extend(postorder_dfs(child))
    visited.append(root.value)
    return visited


def level_order_bfs[T](root: TreeNode[T]) -> list[T]:
    """Visit tree level-by-level using an O(1) collections.deque queue."""
    visited: list[T] = []
    queue: deque[TreeNode[T]] = deque([root])
    while queue:
        node = queue.popleft()
        visited.append(node.value)
        for child in node.children:
            queue.append(child)
    return visited


def main() -> None:
    hotel = TreeNode("Sakura Hotel")
    ops = hotel.add_child(TreeNode("Operations"))
    ops.add_child(TreeNode("Front Desk"))
    ops.add_child(TreeNode("Housekeeping"))
    eng = hotel.add_child(TreeNode("Engineering"))
    eng.add_child(TreeNode("HVAC"))

    print("Pre-order DFS:  ", preorder_dfs(hotel))
    print("Post-order DFS: ", postorder_dfs(hotel))
    print("Level-order BFS:", level_order_bfs(hotel))


if __name__ == "__main__":
    main()
