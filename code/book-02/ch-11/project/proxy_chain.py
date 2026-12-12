"""Caching Proxy & Request Filter Pipeline (Chapter 11 Complete Reference)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class CatalogItem:
    sku: str
    name: str
    price_yen: int


@dataclass(frozen=True, slots=True)
class CatalogRequest:
    client_id: str
    role: str
    sku: str


@dataclass(frozen=True, slots=True)
class CatalogResponse:
    status_code: int
    message: str


class CatalogLookup(Protocol):
    def fetch(self, sku: str) -> CatalogItem: ...


class SlowCatalogSource:
    """Simulates a slow upstream catalog store with call counting."""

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
    """Caches successful SKU lookups and records cache hits and misses."""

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
    """Protection Proxy enforcing caller role before delegating lookup."""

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
    """GoF Object Decorator appending every lookup to an audit trail."""

    def __init__(self, wrapped: CatalogLookup, audit_log: list[str]) -> None:
        self._wrapped = wrapped
        self._audit_log = audit_log

    def fetch(self, sku: str) -> CatalogItem:
        item = self._wrapped.fetch(sku)
        self._audit_log.append(f"FETCH {sku} -> ¥{item.price_yen:,}")
        return item


class RequestHandler(Protocol):
    def handle(self, request: CatalogRequest) -> CatalogResponse: ...


class RoleCheckFilter:
    def __init__(
        self,
        allowed_roles: frozenset[str],
        next_handler: RequestHandler,
    ) -> None:
        self._allowed_roles = allowed_roles
        self._next = next_handler

    def handle(self, request: CatalogRequest) -> CatalogResponse:
        if request.role not in self._allowed_roles:
            return CatalogResponse(
                403, f"Forbidden: role '{request.role}' denied."
            )
        return self._next.handle(request)


class RateLimitFilter:
    def __init__(
        self, max_requests: int, next_handler: RequestHandler
    ) -> None:
        if max_requests <= 0:
            raise ValueError("max_requests must be positive.")
        self._max_requests = max_requests
        self._counts: dict[str, int] = {}
        self._next = next_handler

    def handle(self, request: CatalogRequest) -> CatalogResponse:
        used = self._counts.get(request.client_id, 0) + 1
        self._counts[request.client_id] = used
        if used > self._max_requests:
            return CatalogResponse(
                429, f"Rate limit exceeded for '{request.client_id}'."
            )
        return self._next.handle(request)


class SkuFormatFilter:
    def __init__(self, next_handler: RequestHandler) -> None:
        self._next = next_handler

    def handle(self, request: CatalogRequest) -> CatalogResponse:
        sku = request.sku.strip()
        if "-" not in sku or len(sku) < 5:
            return CatalogResponse(400, f"Malformed SKU: '{request.sku}'")
        return self._next.handle(request)


class CatalogLookupHandler:
    """Terminal handler dispatching validated requests to CatalogLookup."""

    def __init__(self, catalog: CatalogLookup) -> None:
        self._catalog = catalog

    def handle(self, request: CatalogRequest) -> CatalogResponse:
        try:
            item = self._catalog.fetch(request.sku.strip())
        except KeyError:
            return CatalogResponse(404, f"SKU not found: '{request.sku}'")
        return CatalogResponse(
            200, f"{item.sku}: {item.name} (¥{item.price_yen:,})"
        )


def build_pipeline(
    catalog: CatalogLookup,
    allowed_roles: frozenset[str],
    max_requests: int,
) -> RequestHandler:
    terminal = CatalogLookupHandler(catalog)
    sku_check = SkuFormatFilter(terminal)
    rate_limit = RateLimitFilter(max_requests, sku_check)
    return RoleCheckFilter(allowed_roles, rate_limit)


def main() -> None:
    audit_log: list[str] = []
    source = SlowCatalogSource(
        {
            "TEA-01": CatalogItem("TEA-01", "Matcha Gift Tin", 2_400),
            "TOW-02": CatalogItem("TOW-02", "Imabari Bath Towel", 3_800),
        }
    )
    cache = CachingCatalogProxy(source)
    audited = AuditCatalogDecorator(cache, audit_log)
    pipeline = build_pipeline(
        catalog=audited,
        allowed_roles=frozenset({"staff", "admin"}),
        max_requests=3,
    )

    requests = [
        CatalogRequest("guest-9", "guest", "TEA-01"),
        CatalogRequest("desk-1", "staff", "BAD"),
        CatalogRequest("desk-1", "staff", "TEA-01"),
        CatalogRequest("desk-1", "staff", "TEA-01"),
        CatalogRequest("desk-1", "staff", "TOW-02"),
    ]
    for req in requests:
        res = pipeline.handle(req)
        print(f"[{res.status_code}] {res.message}")

    print(
        f"Stats -> hits={cache.hits}, misses={cache.misses}, "
        f"backend_calls={source.backend_calls}, "
        f"audit_entries={len(audit_log)}"
    )


if __name__ == "__main__":
    main()
