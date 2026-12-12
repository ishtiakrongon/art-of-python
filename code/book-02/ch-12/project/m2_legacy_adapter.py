"""Milestone 2: LegacyCsvMapAdapter bridging messy CSV data to EdgeSource."""

from __future__ import annotations

import csv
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


class MapSource(Protocol):
    def load_edges(self) -> list[Edge]: ...


class LegacyCsvMapAdapter:
    """Adapts a legacy CSV walkway feed into clean validated Edge records."""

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


def main() -> None:
    raw_csv = """
from_building,to_building,meters
GATE,LIB,120
GATE,CAFE,70
CAFE,LIB,40
LIB,LAB,90
"""
    adapter = LegacyCsvMapAdapter(raw_csv)
    for edge in adapter.load_edges():
        print(f"{edge.source} <-> {edge.target} ({edge.weight}m)")


if __name__ == "__main__":
    main()
