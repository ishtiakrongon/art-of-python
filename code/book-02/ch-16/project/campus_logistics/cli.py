"""Thin Composition Root & CLI Facade for the Campus Logistics Capstone."""

from __future__ import annotations

from pathlib import Path

from .algorithms import BookSortStrategy, CampusGraph, merge_sort_books
from .domain import BookCopy, CampusBranch, RouteNotFoundError
from .events import AuditLogObserver, EventBus, TransferMetricsObserver
from .persistence import (
    InMemoryCatalogRepo,
    InMemoryUnitOfWork,
    JsonCatalogRepo,
    SnapshotCatalogRepository,
)
from .service import CampusLogisticsService


def build_default_campus_graph() -> CampusGraph:
    """Build a 5-branch connected campus map plus an isolated archive."""
    graph = CampusGraph()
    branches = [
        CampusBranch("MAIN", "Central Library", "Founder Hall"),
        CampusBranch("ENG", "Engineering Annex", "Turing Wing"),
        CampusBranch("SCI", "Science Reading Room", "Curie Building"),
        CampusBranch("MED", "Medical Library", "Pasteur Center"),
        CampusBranch("ART", "Design & Arts Studio", "Kengo Pavilion"),
        CampusBranch("ARCH", "Offsite Vault", "North Annex (Closed)"),
    ]
    for branch in branches:
        graph.add_branch(branch)

    # Weighted courier walking times in minutes
    graph.add_walkway("MAIN", "ENG", 4)
    graph.add_walkway("MAIN", "SCI", 6)
    graph.add_walkway("MAIN", "ART", 5)
    graph.add_walkway("ENG", "SCI", 3)
    graph.add_walkway("ENG", "MED", 9)
    graph.add_walkway("SCI", "MED", 4)
    graph.add_walkway("ART", "SCI", 8)
    # Note: ARCH intentionally has zero walkways to demonstrate rollback!
    return graph


def build_service(
    *,
    storage_path: Path | None = None,
    sort_strategy: BookSortStrategy = merge_sort_books,
) -> tuple[
    CampusLogisticsService,
    AuditLogObserver,
    TransferMetricsObserver,
]:
    """Composition root wiring concrete adapters with zero globals."""
    repo: SnapshotCatalogRepository = (
        JsonCatalogRepo(storage_path)
        if storage_path is not None
        else InMemoryCatalogRepo()
    )
    uow = InMemoryUnitOfWork(repo)
    graph = build_default_campus_graph()
    bus = EventBus()
    audit = AuditLogObserver()
    metrics = TransferMetricsObserver()
    bus.subscribe(audit)
    bus.subscribe(metrics)
    service = CampusLogisticsService(
        uow=uow,
        campus_graph=graph,
        event_bus=bus,
        sort_strategy=sort_strategy,
    )
    return service, audit, metrics


def format_catalog_table(copies: list[BookCopy]) -> str:
    """Render a clean, fixed-width ASCII campus catalog board."""
    header = (
        f"{'COPY':<7} | {'BRANCH':<6} | {'STATE':<10} | "
        f"{'TITLE':<28} | {'BORROWER'}"
    )
    divider = "-" * len(header)
    rows = [header, divider]
    for item in copies:
        who = item.borrower or "-"
        rows.append(
            f"{item.copy_id:<7} | {item.branch_code:<6} | "
            f"{item.state.value:<10} | {item.title:<28} | {who}"
        )
    return "\n".join(rows)


def run_campus_demo(
    service: CampusLogisticsService,
    audit: AuditLogObserver,
    metrics: TransferMetricsObserver,
) -> str:
    """Run an end-to-end shift showcase touching every capstone subsystem."""
    service.register_copy(
        "BK-001",
        "978-0-00-000101-1",
        "Algorithms in Practice",
        "Aoi Ito",
        "MAIN",
    )
    service.register_copy(
        "BK-002",
        "978-0-00-000202-2",
        "Clean Domain Modeling",
        "Ren Takahashi",
        "ENG",
    )
    service.register_copy(
        "BK-003",
        "978-0-00-000303-3",
        "Graph Theory Field Guide",
        "Hana Sato",
        "ART",
    )

    # Full lifecycle: AVAILABLE -> RESERVED -> LOANED -> IN_TRANSIT -> AVAIL
    service.reserve_copy("BK-001", "Kenji Mori")
    service.checkout_copy("BK-001", "Kenji Mori")
    delivery = service.request_transfer("BK-001", "MED")
    service.receive_transfer("BK-001")

    # Checkout BK-002 locally at ENG
    service.checkout_copy("BK-002", "Yuki Tanaka")

    # Attempt transfer to unreachable ARCH -> UoW must roll back cleanly!
    rollback_note = ""
    try:
        service.request_transfer("BK-003", "ARCH")
    except RouteNotFoundError as exc:
        still_art = service.get_copy("BK-003")
        rollback_note = (
            f"Rollback verified: {exc} "
            f"(BK-003 remains {still_art.state.value} at "
            f"{still_art.branch_code})"
        )

    catalog_sorted = service.list_catalog(sort_by="title")
    lines = [
        "=== CAMPUS LIBRARY & LOGISTICS BOARD ===",
        format_catalog_table(catalog_sorted),
        "",
        f"Shortest transfer BK-001: {' -> '.join(delivery.route)} "
        f"({delivery.total_minutes} min)",
        rollback_note,
        "",
        "--- Audit Trail ---",
        *audit.entries,
        "",
        "--- Shift Metrics ---",
        (
            f"Loans: {metrics.loans_issued} | "
            f"Transfers dispatched: {metrics.transfers_dispatched} | "
            f"Arrived: {metrics.transfers_arrived} | "
            f"Total route mins: {metrics.total_route_minutes}"
        ),
    ]
    return "\n".join(lines)


def main() -> None:
    service, audit, metrics = build_service()
    print(run_campus_demo(service, audit, metrics))
