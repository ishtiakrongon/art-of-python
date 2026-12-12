"""Focused demo: Composition Root injecting Strategy + Observer cleanly."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class CatalogItem:
    code: str
    title: str


class SortStrategy(Protocol):
    def __call__(
        self,
        items: Sequence[CatalogItem],
        key: Callable[[CatalogItem], str],
    ) -> list[CatalogItem]: ...


def builtin_timsort(
    items: Sequence[CatalogItem], key: Callable[[CatalogItem], str]
) -> list[CatalogItem]:
    return sorted(items, key=key)


def compose_catalog_listing(
    items: Sequence[CatalogItem],
    *,
    sort_strategy: SortStrategy = builtin_timsort,
) -> list[str]:
    """Dependencies arrive through parameters—zero global singletons."""
    ordered = sort_strategy(items, lambda item: item.title.casefold())
    return [f"{item.code}: {item.title}" for item in ordered]


if __name__ == "__main__":
    sample = [
        CatalogItem("BK-2", "Graph Routing"),
        CatalogItem("BK-1", "Algorithms"),
    ]
    for line in compose_catalog_listing(sample):
        print(line)
