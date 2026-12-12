"""Dijkstra & MST Campus Delivery Router (Chapter 12 Complete Reference)."""

from __future__ import annotations

import csv
import heapq
import io
from dataclasses import dataclass
from typing import Protocol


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


class MapSource(Protocol):
    def load_edges(self) -> list[Edge]: ...


class LegacyCsvMapAdapter:
    """Adapter converting a legacy CSV campus map into typed Edge objects."""

    def __init__(self, csv_text: str) -> None:
        self._csv_text = csv_text

    def load_edges(self) -> list[Edge]:
        reader = csv.DictReader(io.StringIO(self._csv_text.strip()))
        edges: list[Edge] = []
        for row in reader:
            src = row["from_building"].strip()
            dst = row["to_building"].strip()
            meters = int(row["meters"].strip())
            edges.append(Edge(src, dst, meters))
        return edges


class WeightedGraph:
    """Adjacency-list graph enforcing non-negative edge weights."""

    def __init__(self) -> None:
        self._adj: dict[str, list[tuple[str, int]]] = {}

    def add_node(self, node: str) -> None:
        key = node.strip()
        if not key:
            raise ValueError("Node name must not be blank.")
        self._adj.setdefault(key, [])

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


class CampusRouterFacade:
    """Facade hiding map adaptation, graph building, Dijkstra, and Prim."""

    def __init__(self, source: MapSource) -> None:
        self._graph = WeightedGraph()
        for edge in source.load_edges():
            self._graph.add_edge(edge.source, edge.target, edge.weight)

    def buildings(self) -> tuple[str, ...]:
        return self._graph.nodes()

    def best_route(self, start: str, goal: str) -> RoutePlan:
        return dijkstra_shortest_path(self._graph, start, goal)

    def cable_backbone(self, start: str) -> SpanningTree:
        return prim_minimum_spanning_tree(self._graph, start)


SAMPLE_CAMPUS_CSV = """
from_building,to_building,meters
GATE,CAFE,70
GATE,LIB,120
CAFE,LIB,40
CAFE,DORM,160
LIB,LAB,90
LIB,DORM,110
LAB,DORM,50
"""


def main() -> None:
    adapter = LegacyCsvMapAdapter(SAMPLE_CAMPUS_CSV)
    router = CampusRouterFacade(adapter)

    route = router.best_route("GATE", "DORM")
    print(
        f"Best route GATE -> DORM: {' -> '.join(route.path)} "
        f"({route.total_distance}m)"
    )

    mst = router.cable_backbone("GATE")
    print(f"Minimum cable backbone ({mst.total_cost}m total):")
    for edge in mst.edges:
        print(f"  {edge.source} -- {edge.target} ({edge.weight}m)")


if __name__ == "__main__":
    main()
