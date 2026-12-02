"""Adjacency-list graph: BFS, DFS, and 3-color cycle detection in O(V + E)."""

from __future__ import annotations

from collections import deque


def bfs_order(graph: dict[str, list[str]], start: str) -> list[str]:
    """Breadth-first traversal exploring neighbors layer by layer."""
    visited: set[str] = {start}
    order: list[str] = []
    queue: deque[str] = deque([start])

    while queue:
        node = queue.popleft()
        order.append(node)
        for neighbor in graph.get(node, []):
            if neighbor not in visited:
                visited.add(neighbor)
                queue.append(neighbor)
    return order


def dfs_order(graph: dict[str, list[str]], start: str) -> list[str]:
    """Depth-first traversal using recursion in O(V + E) time."""
    visited: set[str] = set()
    order: list[str] = []

    def visit(node: str) -> None:
        visited.add(node)
        order.append(node)
        for neighbor in graph.get(node, []):
            if neighbor not in visited:
                visit(neighbor)

    visit(start)
    return order


def has_cycle(graph: dict[str, list[str]]) -> bool:
    """Detect directed cycles via 3-color DFS (0=new, 1=active, 2=done)."""
    state: dict[str, int] = {}

    def dfs(node: str) -> bool:
        state[node] = 1  # Currently on the active recursion stack
        for neighbor in graph.get(node, []):
            neighbor_state = state.get(neighbor, 0)
            if neighbor_state == 1:
                return True  # Back-edge found -> cycle!
            if neighbor_state == 0 and dfs(neighbor):
                return True
        state[node] = 2  # Fully explored
        return False

    return any(state.get(node, 0) == 0 and dfs(node) for node in graph)


def main() -> None:
    dag = {
        "checkout": ["strip_linens", "inspect_minibar"],
        "strip_linens": ["make_bed"],
        "inspect_minibar": ["final_check"],
        "make_bed": ["final_check"],
        "final_check": [],
    }
    cyclic = {
        "A": ["B"],
        "B": ["C"],
        "C": ["A"],
    }
    print("BFS from checkout:", bfs_order(dag, "checkout"))
    print("DFS from checkout:", dfs_order(dag, "checkout"))
    print("DAG has cycle?   ", has_cycle(dag))
    print("Cyclic has cycle?", has_cycle(cyclic))


if __name__ == "__main__":
    main()
