"""Milestone 1: CatalogLookup Protocol, SlowCatalogSource & CachingProxy."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class CatalogItem:
    sku: str
    name: str
    price_yen: int


class CatalogLookup(Protocol):
    def fetch(self, sku: str) -> CatalogItem: ...


class SlowCatalogSource:
    """Simulates a slow database or upstream catalog API."""

    def __init__(self, items: dict[str, CatalogItem]) -> None:
        self._items = dict(items)
        self.backend_calls = 0

    def fetch(self, sku: str) -> CatalogItem:
        self.backend_calls += 1
        item = self._items.get(sku)
        if item is None:
            raise KeyError(f"Unknown SKU: '{sku}'")
        return item


class CachingCatalogProxy:
    """Caches successful SKU lookups and tracks hit/miss metrics."""

    def __init__(self, source: CatalogLookup) -> None:
        self._source = source
        self._cache: dict[str, CatalogItem] = {}
        self.hits = 0
        self.misses = 0

    def fetch(self, sku: str) -> CatalogItem:
        cached = self._cache.get(sku)
        if cached is not None:
            self.hits += 1
            return cached
        self.misses += 1
        item = self._source.fetch(sku)
        self._cache[sku] = item
        return item


def main() -> None:
    source = SlowCatalogSource(
        {
            "TEA-01": CatalogItem("TEA-01", "Matcha Gift Tin", 2_400),
            "TOW-02": CatalogItem("TOW-02", "Imabari Bath Towel", 3_800),
        }
    )
    proxy = CachingCatalogProxy(source)
    print(proxy.fetch("TEA-01"))
    print(proxy.fetch("TEA-01"))
    print(
        f"Hits={proxy.hits}, Misses={proxy.misses}, "
        f"BackendCalls={source.backend_calls}"
    )


if __name__ == "__main__":
    main()
