"""Intentional Debugging Lab: negative edge breaks Dijkstra silently."""

from __future__ import annotations

import heapq


def naive_dijkstra_no_revisit(
    adj: dict[str, list[tuple[str, int]]],
    start: str,
    goal: str,
) -> int:
    """Locks each popped node permanently—breaks with negative weights!"""
    settled: set[str] = set()
    distances: dict[str, int] = {start: 0}
    heap: list[tuple[int, str]] = [(0, start)]

    while heap:
        curr_dist, node = heapq.heappop(heap)
        if node in settled:
            continue
        settled.add(node)
        if node == goal:
            return curr_dist
        for neighbor, weight in adj.get(node, []):
            if neighbor in settled:
                continue
            cand = curr_dist + weight
            if cand < distances.get(neighbor, cand + 1):
                distances[neighbor] = cand
                heapq.heappush(heap, (cand, neighbor))
    raise ValueError("Unreachable")


def trigger_bug() -> None:
    # True shortest path A -> C -> B has cost 5 + (-4) = 1.
    # Naive Dijkstra pops B first with cost 2, settles B permanently,
    # and never discovers the cheaper path via C!
    bad_graph = {
        "A": [("B", 2), ("C", 5)],
        "B": [],
        "C": [("B", -4)],
    }
    reported = naive_dijkstra_no_revisit(bad_graph, "A", "B")
    true_shortest = 1
    if reported != true_shortest:
        raise AssertionError(
            f"Negative weight broke Dijkstra! Reported {reported}, "
            f"true shortest path is {true_shortest}"
        )
