"""Standalone Dijkstra shortest-path trace using heapq."""

from __future__ import annotations

import heapq


def dijkstra(
    adj: dict[str, list[tuple[str, int]]],
    start: str,
    goal: str,
) -> tuple[int, list[str]]:
    distances: dict[str, int] = {start: 0}
    parents: dict[str, str | None] = {start: None}
    heap: list[tuple[int, str]] = [(0, start)]

    while heap:
        curr_dist, node = heapq.heappop(heap)
        if curr_dist > distances.get(node, curr_dist + 1):
            continue  # Skip stale priority-queue entry
        if node == goal:
            break
        for neighbor, weight in adj.get(node, []):
            candidate = curr_dist + weight
            if candidate < distances.get(neighbor, candidate + 1):
                distances[neighbor] = candidate
                parents[neighbor] = node
                heapq.heappush(heap, (candidate, neighbor))

    if goal not in distances:
        raise ValueError(f"No path from {start!r} to {goal!r}.")

    path: list[str] = []
    step: str | None = goal
    while step is not None:
        path.append(step)
        step = parents[step]
    path.reverse()
    return distances[goal], path


def main() -> None:
    graph = {
        "GATE": [("LIB", 4), ("CAFE", 2)],
        "CAFE": [("LIB", 1), ("LAB", 7)],
        "LIB": [("LAB", 3)],
        "LAB": [],
    }
    dist, path = dijkstra(graph, "GATE", "LAB")
    print(f"Shortest path: {' -> '.join(path)} ({dist}m)")


if __name__ == "__main__":
    main()
