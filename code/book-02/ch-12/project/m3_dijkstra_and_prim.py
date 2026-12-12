"""Milestone 3: Dijkstra shortest-path & Prim's MST algorithms."""

from __future__ import annotations

import heapq
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Edge:
    source: str
    target: str
    weight: int

    def __post_init__(self) -> None:
        if not self.source.strip() or not self.target.strip():
            raise ValueError("Node names must not be blank.")
        if self.weight < 0:
            raise ValueError(
                f"Edge weight must be non-negative, got {self.weight}."
            )


@dataclass(frozen=True, slots=True)
class RoutePlan:
    total_distance: int
    path: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class SpanningTree:
    total_cost: int
    edges: tuple[Edge, ...]


class WeightedGraph:
    def __init__(self) -> None:
        self._adj: dict[str, list[tuple[str, int]]] = {}

    def add_edge(
        self,
        source: str,
        target: str,
        weight: int,
        *,
        bidirectional: bool = True,
    ) -> None:
        edge = Edge(source.strip(), target.strip(), weight)
        self._adj.setdefault(edge.source, []).append(
            (edge.target, edge.weight)
        )
        self._adj.setdefault(edge.target, [])
        if bidirectional:
            self._adj[edge.target].append((edge.source, edge.weight))

    def neighbors(self, node: str) -> tuple[tuple[str, int], ...]:
        if node not in self._adj:
            raise KeyError(f"Unknown node: '{node}'")
        return tuple(self._adj[node])

    def nodes(self) -> tuple[str, ...]:
        return tuple(sorted(self._adj))


def dijkstra_shortest_path(
    graph: WeightedGraph,
    start: str,
    goal: str,
) -> RoutePlan:
    known = set(graph.nodes())
    if start not in known:
        raise KeyError(f"Unknown start node: '{start}'")
    if goal not in known:
        raise KeyError(f"Unknown goal node: '{goal}'")

    distances: dict[str, int] = {start: 0}
    parents: dict[str, str | None] = {start: None}
    heap: list[tuple[int, str]] = [(0, start)]

    while heap:
        curr_dist, node = heapq.heappop(heap)
        if curr_dist > distances.get(node, curr_dist + 1):
            continue
        if node == goal:
            break
        for neighbor, weight in graph.neighbors(node):
            candidate = curr_dist + weight
            if candidate < distances.get(neighbor, candidate + 1):
                distances[neighbor] = candidate
                parents[neighbor] = node
                heapq.heappush(heap, (candidate, neighbor))

    if goal not in distances:
        raise ValueError(f"No route exists from '{start}' to '{goal}'.")

    path: list[str] = []
    step: str | None = goal
    while step is not None:
        path.append(step)
        step = parents[step]
    path.reverse()
    return RoutePlan(total_distance=distances[goal], path=tuple(path))


def prim_minimum_spanning_tree(
    graph: WeightedGraph,
    start: str,
) -> SpanningTree:
    all_nodes = graph.nodes()
    if start not in all_nodes:
        raise KeyError(f"Unknown start node: '{start}'")

    visited: set[str] = {start}
    chosen: list[Edge] = []
    total_cost = 0
    heap: list[tuple[int, str, str]] = [
        (weight, start, nbr) for nbr, weight in graph.neighbors(start)
    ]
    heapq.heapify(heap)

    while heap and len(visited) < len(all_nodes):
        weight, src, dst = heapq.heappop(heap)
        if dst in visited:
            continue
        visited.add(dst)
        chosen.append(Edge(src, dst, weight))
        total_cost += weight
        for nbr, next_weight in graph.neighbors(dst):
            if nbr not in visited:
                heapq.heappush(heap, (next_weight, dst, nbr))

    if len(visited) != len(all_nodes):
        raise ValueError("Graph is disconnected; no spanning tree exists.")

    return SpanningTree(total_cost=total_cost, edges=tuple(chosen))


def main() -> None:
    g = WeightedGraph()
    g.add_edge("GATE", "LIB", 120)
    g.add_edge("GATE", "CAFE", 70)
    g.add_edge("CAFE", "LIB", 40)
    g.add_edge("LIB", "LAB", 90)
    print(dijkstra_shortest_path(g, "GATE", "LAB"))
    print(prim_minimum_spanning_tree(g, "GATE"))


if __name__ == "__main__":
    main()
