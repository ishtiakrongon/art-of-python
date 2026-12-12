"""Milestone 3: Composable Chain of Responsibility request filters."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class CatalogRequest:
    client_id: str
    role: str
    sku: str


@dataclass(frozen=True, slots=True)
class CatalogResponse:
    status_code: int
    message: str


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


class OkStubHandler:
    def handle(self, request: CatalogRequest) -> CatalogResponse:
        return CatalogResponse(200, f"Accepted lookup for {request.sku}")


def main() -> None:
    pipeline: RequestHandler = RoleCheckFilter(
        frozenset({"staff", "admin"}),
        RateLimitFilter(2, SkuFormatFilter(OkStubHandler())),
    )
    samples = [
        CatalogRequest("guest-1", "guest", "TEA-01"),
        CatalogRequest("desk-1", "staff", "BAD"),
        CatalogRequest("desk-1", "staff", "TEA-01"),
        CatalogRequest("desk-1", "staff", "TEA-01"),
    ]
    for req in samples:
        print(pipeline.handle(req))


if __name__ == "__main__":
    main()
