"""Public exports for the Book II Capstone: Campus Logistics System."""

from __future__ import annotations

from .algorithms import (
    BookSortStrategy,
    CampusGraph,
    RouteResult,
    merge_sort_books,
    shortest_transfer_route,
    timsort_books,
)
from .cli import build_default_campus_graph, build_service, run_campus_demo
from .domain import (
    ALLOWED_TRANSITIONS,
    BookCopy,
    CampusBranch,
    CopyNotFoundError,
    DeliveryRequest,
    DuplicateCopyError,
    InvalidIsbnError,
    InvalidStateTransitionError,
    Isbn,
    LoanState,
    LogisticsError,
    PersistenceError,
    RouteNotFoundError,
)
from .events import (
    AuditLogObserver,
    CopyLoaned,
    CopyReserved,
    CopyReturned,
    EventBus,
    EventObserver,
    LogisticsEvent,
    TransferArrived,
    TransferDispatched,
    TransferMetricsObserver,
)
from .persistence import (
    CatalogRepository,
    InMemoryCatalogRepo,
    InMemoryUnitOfWork,
    JsonCatalogRepo,
    LogisticsUnitOfWork,
)
from .service import CampusLogisticsService

__all__ = [
    "ALLOWED_TRANSITIONS",
    "AuditLogObserver",
    "BookCopy",
    "BookSortStrategy",
    "CampusBranch",
    "CampusGraph",
    "CampusLogisticsService",
    "CatalogRepository",
    "CopyLoaned",
    "CopyNotFoundError",
    "CopyReserved",
    "CopyReturned",
    "DeliveryRequest",
    "DuplicateCopyError",
    "EventBus",
    "EventObserver",
    "InMemoryCatalogRepo",
    "InMemoryUnitOfWork",
    "InvalidIsbnError",
    "InvalidStateTransitionError",
    "Isbn",
    "JsonCatalogRepo",
    "LoanState",
    "LogisticsError",
    "LogisticsEvent",
    "LogisticsUnitOfWork",
    "PersistenceError",
    "RouteNotFoundError",
    "RouteResult",
    "TransferArrived",
    "TransferDispatched",
    "TransferMetricsObserver",
    "build_default_campus_graph",
    "build_service",
    "merge_sort_books",
    "run_campus_demo",
    "shortest_transfer_route",
    "timsort_books",
]
