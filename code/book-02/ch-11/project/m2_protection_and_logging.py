"""Milestone 2: Stacking RoleProtectionProxy and AuditCatalogDecorator."""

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


class RoleProtectionProxy:
    """Blocks unauthorized roles before touching the wrapped catalog."""

    def __init__(
        self,
        wrapped: CatalogLookup,
        caller_role: str,
        allowed_roles: frozenset[str],
    ) -> None:
        self._wrapped = wrapped
        self._caller_role = caller_role
        self._allowed_roles = allowed_roles

    def fetch(self, sku: str) -> CatalogItem:
        if self._caller_role not in self._allowed_roles:
            raise PermissionError(
                f"Role '{self._caller_role}' is not authorized."
            )
        return self._wrapped.fetch(sku)


class AuditCatalogDecorator:
    """GoF Object Decorator recording every lookup transparently."""

    def __init__(self, wrapped: CatalogLookup, audit_log: list[str]) -> None:
        self._wrapped = wrapped
        self._audit_log = audit_log

    def fetch(self, sku: str) -> CatalogItem:
        item = self._wrapped.fetch(sku)
        self._audit_log.append(f"FETCH {sku} -> ¥{item.price_yen:,}")
        return item


def main() -> None:
    audit_log: list[str] = []
    source = SlowCatalogSource(
        {"TEA-01": CatalogItem("TEA-01", "Matcha Gift Tin", 2_400)}
    )
    cache = CachingCatalogProxy(source)
    audited = AuditCatalogDecorator(cache, audit_log)
    protected = RoleProtectionProxy(
        audited,
        caller_role="staff",
        allowed_roles=frozenset({"staff", "admin"}),
    )
    print(protected.fetch("TEA-01"))
    print(protected.fetch("TEA-01"))
    print(f"Audit entries: {audit_log}")


if __name__ == "__main__":
    main()
