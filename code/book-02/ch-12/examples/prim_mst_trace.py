"""Standalone Prim's Minimum Spanning Tree (MST) using heapq."""

from __future__ import annotations

import heapq


def prim_mst(
    adj: dict[str, list[tuple[str, int]]],
    start: str,
) -> tuple[int, list[tuple[str, str, int]]]:
    visited: set[str] = {start}
    edges: list[tuple[str, str, int]] = []
    total_cost = 0
    heap: list[tuple[int, str, str]] = [
        (weight, start, neighbor) for neighbor, weight in adj[start]
    ]
    heapq.heapify(heap)

    while heap and len(visited) < len(adj):
        weight, src, dst = heapq.heappop(heap)
        if dst in visited:
            continue
        visited.add(dst)
        edges.append((src, dst, weight))
        total_cost += weight
        for neighbor, next_weight in adj[dst]:
            if neighbor not in visited:
                heapq.heappush(heap, (next_weight, dst, neighbor))

    return total_cost, edges


def main() -> None:
    graph = {
        "GATE": [("LIB", 4), ("CAFE", 2)],
        "CAFE": [("GATE", 2), ("LIB", 1), ("LAB", 7)],
        "LIB": [("GATE", 4), ("CAFE", 1), ("LAB", 3)],
        "LAB": [("CAFE", 7), ("LIB", 3)],
    }
    cost, mst_edges = prim_mst(graph, "GATE")
    print(f"MST total cost: {cost}")
    for src, dst, w in mst_edges:
        print(f"  {src} -- {dst} ({w})")


if __name__ == "__main__":
    main()
