"""Milestone 1: Validated WeightedGraph with non-negative weight guard."""

from __future__ import annotations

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


class WeightedGraph:
    """Undirected weighted graph guarding non-negative edge invariants."""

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


def main() -> None:
    graph = WeightedGraph()
    graph.add_edge("GATE", "LIB", 120)
    graph.add_edge("LIB", "LAB", 80)
    print(f"Nodes: {graph.nodes()}")
    print(f"LIB neighbors: {graph.neighbors('LIB')}")


if __name__ == "__main__":
    main()
