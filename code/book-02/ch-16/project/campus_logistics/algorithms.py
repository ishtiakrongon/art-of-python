"""Algorithmic engines: Strategy sorting and Dijkstra campus routing."""

from __future__ import annotations

import heapq
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Protocol

from .domain import BookCopy, CampusBranch, RouteNotFoundError

type SortKey = Callable[[BookCopy], tuple[str, ...]]


class BookSortStrategy(Protocol):
    """Pluggable sorting Strategy for catalog listings."""

    def __call__(
        self, copies: Sequence[BookCopy], key: SortKey
    ) -> list[BookCopy]: ...


def merge_sort_books(
    copies: Sequence[BookCopy], key: SortKey
) -> list[BookCopy]:
    """Stable O(n log n) recursive Merge Sort for BookCopy sequences."""
    items = list(copies)
    if len(items) <= 1:
        return items

    mid = len(items) // 2
    left = merge_sort_books(items[:mid], key)
    right = merge_sort_books(items[mid:], key)
    return _merge(left, right, key)


def _merge(
    left: list[BookCopy], right: list[BookCopy], key: SortKey
) -> list[BookCopy]:
    merged: list[BookCopy] = []
    i = 0
    j = 0
    while i < len(left) and j < len(right):
        # <= guarantees stability when sort keys compare equal
        if key(left[i]) <= key(right[j]):
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1
    merged.extend(left[i:])
    merged.extend(right[j:])
    return merged


def timsort_books(copies: Sequence[BookCopy], key: SortKey) -> list[BookCopy]:
    """Python built-in Timsort: O(n log n) worst, O(n) nearly sorted."""
    return sorted(copies, key=key)


@dataclass(frozen=True, slots=True)
class RouteResult:
    """Shortest campus walkway route returned by Dijkstra's algorithm."""

    path: tuple[str, ...]
    total_minutes: int


class CampusGraph:
    """Weighted graph of campus library branches and courier walkways."""

    def __init__(self) -> None:
        self._branches: dict[str, CampusBranch] = {}
        self._adjacency: dict[str, dict[str, int]] = {}

    def add_branch(self, branch: CampusBranch) -> None:
        code = branch.code.upper()
        normalized = CampusBranch(code, branch.name, branch.building)
        self._branches[code] = normalized
        self._adjacency.setdefault(code, {})

    def add_walkway(
        self,
        origin: str,
        destination: str,
        minutes: int,
        *,
        bidirectional: bool = True,
    ) -> None:
        if minutes < 0:
            raise ValueError(
                f"Walkway minutes must be non-negative, got {minutes}."
            )
        src = origin.upper()
        dst = destination.upper()
        if src not in self._branches or dst not in self._branches:
            raise ValueError(
                f"Both branches ({src}, {dst}) must be registered first."
            )
        self._adjacency[src][dst] = minutes
        if bidirectional:
            self._adjacency[dst][src] = minutes

    def has_branch(self, code: str) -> bool:
        return code.upper() in self._branches

    def neighbors(self, code: str) -> list[tuple[str, int]]:
        adj = self._adjacency.get(code.upper(), {})
        return sorted(adj.items(), key=lambda pair: pair[0])

    def branch_codes(self) -> list[str]:
        return sorted(self._branches)


def shortest_transfer_route(
    graph: CampusGraph, start: str, goal: str
) -> RouteResult:
    """Compute shortest inter-branch transfer route via Dijkstra + heapq."""
    origin = start.upper()
    target = goal.upper()
    if not graph.has_branch(origin) or not graph.has_branch(target):
        raise RouteNotFoundError(
            f"Unknown campus branch in transfer {origin} -> {target}."
        )
    if origin == target:
        return RouteResult(path=(origin,), total_minutes=0)

    distances: dict[str, int] = {origin: 0}
    previous: dict[str, str] = {}
    heap: list[tuple[int, str]] = [(0, origin)]
    visited: set[str] = set()

    while heap:
        current_dist, current = heapq.heappop(heap)
        if current in visited:
            continue
        visited.add(current)

        if current == target:
            break

        for neighbor, weight in graph.neighbors(current):
            if neighbor in visited:
                continue
            candidate = current_dist + weight
            if candidate < distances.get(neighbor, 10**9):
                distances[neighbor] = candidate
                previous[neighbor] = current
                heapq.heappush(heap, (candidate, neighbor))

    if target not in distances:
        raise RouteNotFoundError(
            f"No campus courier path connects {origin} -> {target}."
        )

    path_nodes: list[str] = [target]
    cursor = target
    while cursor != origin:
        cursor = previous[cursor]
        path_nodes.append(cursor)
    path_nodes.reverse()
    return RouteResult(
        path=tuple(path_nodes), total_minutes=distances[target]
    )
