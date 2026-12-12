"""Object Adapter bridging a legacy semicolon map feed to a clean Protocol."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class Edge:
    source: str
    target: str
    weight: int


class EdgeSource(Protocol):
    def read_edges(self) -> list[Edge]: ...


class LegacyWalkwayFeed:
    """Third-party feed with an incompatible string-list interface."""

    def fetch_raw_lines(self) -> list[str]:
        return [
            "GATE;LIB;120",
            "LIB;LAB;80",
            "GATE;CAFE;90",
        ]


class LegacyWalkwayAdapter:
    """Adapts LegacyWalkwayFeed to our clean EdgeSource Protocol."""

    def __init__(self, feed: LegacyWalkwayFeed) -> None:
        self._feed = feed

    def read_edges(self) -> list[Edge]:
        edges: list[Edge] = []
        for raw in self._feed.fetch_raw_lines():
            src, dst, dist_text = raw.split(";")
            edges.append(Edge(src.strip(), dst.strip(), int(dist_text)))
        return edges


def summarize_edges(source: EdgeSource) -> int:
    return sum(edge.weight for edge in source.read_edges())


def main() -> None:
    adapter = LegacyWalkwayAdapter(LegacyWalkwayFeed())
    print(f"Total walkway meters: {summarize_edges(adapter)}")


if __name__ == "__main__":
    main()
