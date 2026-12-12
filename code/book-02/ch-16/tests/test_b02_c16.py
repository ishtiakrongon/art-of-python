"""Pytest verification suite for Book II, Chapter 16 (Capstone)."""

from __future__ import annotations

import importlib
import importlib.util
import json
import sys
from pathlib import Path

import pytest

CH16_DIR = Path(__file__).resolve().parent.parent
PACKAGE_DIR = CH16_DIR / "project" / "campus_logistics"
EXAMPLES_DIR = CH16_DIR / "examples"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def load_campus_package():
    pkg_name = "b02_c16_campus_logistics"
    spec = importlib.util.spec_from_file_location(
        pkg_name,
        PACKAGE_DIR / "__init__.py",
        submodule_search_locations=[str(PACKAGE_DIR)],
    )
    assert spec is not None and spec.loader is not None
    package = importlib.util.module_from_spec(spec)
    sys.modules[pkg_name] = package
    spec.loader.exec_module(package)
    return package


cl = load_campus_package()
cl_cli = importlib.import_module("b02_c16_campus_logistics.cli")
ex_life = load_module(
    EXAMPLES_DIR / "transfer_lifecycle_demo.py", "b02_c16_ex_life"
)
ex_comp = load_module(
    EXAMPLES_DIR / "composition_root_demo.py", "b02_c16_ex_comp"
)
ex_bug = load_module(
    EXAMPLES_DIR / "errors" / "boundary_violation_bug.py", "b02_c16_ex_bug"
)


@pytest.fixture(params=["memory", "json"])
def wired_system(request: pytest.FixtureRequest, tmp_path: Path):
    """Run every contract test against BOTH InMemory and JSON repos."""
    storage_path = (
        tmp_path / "catalog.json" if request.param == "json" else None
    )
    return cl.build_service(
        storage_path=storage_path,
        sort_strategy=cl.merge_sort_books,
    )


# ---------------------------------------------------------------------------
# 1. Domain Value Objects & State Machine Contract Tests (Memory + JSON)
# ---------------------------------------------------------------------------


def test_isbn_normalization_and_validation() -> None:
    isbn = cl.Isbn("978-0-00-000101-1")
    assert isbn.digits == "9780000001011"
    assert isbn.formatted == "978-0-000-00101-1"

    for bad in ["12345", "978-ABC-000101-1", "111-0-00-000101-1"]:
        with pytest.raises(cl.InvalidIsbnError):
            cl.Isbn(bad)


def test_full_loan_and_transfer_lifecycle_both_backends(wired_system) -> None:
    service, audit, metrics = wired_system
    created = service.register_copy(
        "BK-10",
        "978-0-00-000101-1",
        "Systems Design",
        "Hana Sato",
        "MAIN",
    )
    assert created.state == cl.LoanState.AVAILABLE

    reserved = service.reserve_copy("BK-10", "Kenji Mori")
    assert reserved.state == cl.LoanState.RESERVED
    assert reserved.borrower == "Kenji Mori"

    # Wrong borrower cannot hijack another user's reservation
    with pytest.raises(cl.InvalidStateTransitionError):
        service.checkout_copy("BK-10", "Aoi Ito")

    loaned = service.checkout_copy("BK-10", "Kenji Mori")
    assert loaned.state == cl.LoanState.LOANED

    delivery = service.request_transfer("BK-10", "MED")
    assert delivery.route == ("MAIN", "SCI", "MED")
    assert delivery.total_minutes == 10
    in_transit = service.get_copy("BK-10")
    assert in_transit.state == cl.LoanState.IN_TRANSIT

    arrived = service.receive_transfer("BK-10")
    assert arrived.state == cl.LoanState.AVAILABLE
    assert arrived.branch_code == "MED"
    assert arrived.transit_destination is None

    # Observers received exact post-commit notifications
    assert metrics.loans_issued == 1
    assert metrics.transfers_dispatched == 1
    assert metrics.transfers_arrived == 1
    assert metrics.total_route_minutes == 10
    assert len(audit.entries) == 4


def test_illegal_state_transitions_preserve_consistent_state(
    wired_system,
) -> None:
    service, _audit, _metrics = wired_system
    service.register_copy(
        "BK-20", "978-0-00-000202-2", "Domain Patterns", "Ren", "ENG"
    )

    with pytest.raises(cl.DuplicateCopyError):
        service.register_copy(
            "BK-20", "978-0-00-000202-2", "Domain Patterns", "Ren", "ENG"
        )

    # Cannot return an AVAILABLE copy or receive a non-IN_TRANSIT copy
    with pytest.raises(cl.InvalidStateTransitionError):
        service.return_copy("BK-20")
    with pytest.raises(cl.InvalidStateTransitionError):
        service.receive_transfer("BK-20")

    # Dispatch to MED -> cannot checkout while IN_TRANSIT
    service.request_transfer("BK-20", "MED")
    with pytest.raises(cl.InvalidStateTransitionError):
        service.checkout_copy("BK-20", "Yuki")

    still_transit = service.get_copy("BK-20")
    assert still_transit.state == cl.LoanState.IN_TRANSIT
    assert still_transit.borrower is None


# ---------------------------------------------------------------------------
# 2. Unit of Work Atomic Rollback & Post-Commit Event Safety (Memory + JSON)
# ---------------------------------------------------------------------------


def test_failed_transfer_route_rolls_back_state_and_suppresses_events(
    wired_system,
) -> None:
    service, audit, metrics = wired_system
    service.register_copy(
        "BK-30", "978-0-00-000303-3", "Graph Field Guide", "Hana", "ART"
    )

    with pytest.raises(cl.RouteNotFoundError):
        service.request_transfer("BK-30", "ARCH")

    # Copy was NOT left stranded IN_TRANSIT; zero deliveries; zero events!
    reloaded = service.get_copy("BK-30")
    assert reloaded.state == cl.LoanState.AVAILABLE
    assert reloaded.branch_code == "ART"
    assert reloaded.transit_destination is None
    assert service.list_deliveries() == []
    assert audit.entries == []
    assert metrics.transfers_dispatched == 0


# ---------------------------------------------------------------------------
# 3. Strategy Sorting Parity & Dijkstra Shortest-Path Tests
# ---------------------------------------------------------------------------


def test_merge_sort_and_timsort_strategy_parity() -> None:
    copies = [
        cl.BookCopy(
            "C3", cl.Isbn("978-0-00-000103-1"), "zeta", "Mori", "SCI"
        ),
        cl.BookCopy(
            "C1", cl.Isbn("978-0-00-000101-1"), "Alpha", "Sato", "MAIN"
        ),
        cl.BookCopy(
            "C2", cl.Isbn("978-0-00-000102-1"), "alpha", "Ito", "ENG"
        ),
    ]

    # Stability test: key compares only casefolded title
    def title_only(item) -> tuple[str, ...]:
        return (item.title.casefold(),)

    merged = cl.merge_sort_books(copies, title_only)
    timsorted = cl.timsort_books(copies, title_only)
    assert [c.copy_id for c in merged] == ["C1", "C2", "C3"]
    assert [c.copy_id for c in timsorted] == ["C1", "C2", "C3"]


def test_dijkstra_shortest_path_and_guards() -> None:
    graph = cl.build_default_campus_graph()

    # MAIN -> SCI (6) -> MED (4) = 10 beats MAIN -> ENG (4) -> MED (9) = 13
    result = cl.shortest_transfer_route(graph, "MAIN", "MED")
    assert result.path == ("MAIN", "SCI", "MED")
    assert result.total_minutes == 10

    # Zero-hop same-branch transfer
    same = cl.shortest_transfer_route(graph, "ENG", "ENG")
    assert same.path == ("ENG",)
    assert same.total_minutes == 0

    # Isolated branch or unknown branch raises RouteNotFoundError
    with pytest.raises(cl.RouteNotFoundError):
        cl.shortest_transfer_route(graph, "MAIN", "ARCH")
    with pytest.raises(cl.RouteNotFoundError):
        cl.shortest_transfer_route(graph, "MAIN", "GHOST")

    # Negative walkway rejected immediately
    with pytest.raises(ValueError, match="non-negative"):
        graph.add_walkway("MAIN", "ENG", -2)


# ---------------------------------------------------------------------------
# 4. JSON Corrupt-File Translation, CLI Demo & Debugging Lab
# ---------------------------------------------------------------------------


def test_json_repo_corrupt_data_translates_to_persistence_error(
    tmp_path: Path,
) -> None:
    store = tmp_path / "corrupt.json"
    repo = cl.JsonCatalogRepo(store)

    store.write_text("{not valid json", encoding="utf-8")
    with pytest.raises(cl.PersistenceError, match="Failed to read"):
        repo.list_all()

    store.write_text('{"copy_id": "BK-1"}', encoding="utf-8")
    with pytest.raises(cl.PersistenceError, match="expected a JSON list"):
        repo.list_all()

    store.write_text(
        json.dumps([{"copy_id": "BK-1", "isbn": "BAD"}]), encoding="utf-8"
    )
    with pytest.raises(cl.PersistenceError, match="Invalid book copy record"):
        repo.list_all()


def test_cli_demo_examples_and_debugging_lab(tmp_path: Path) -> None:
    service, audit, metrics = cl.build_service()
    output = cl_cli.run_campus_demo(service, audit, metrics)

    assert "CAMPUS LIBRARY & LOGISTICS BOARD" in output
    assert "MAIN -> SCI -> MED (10 min)" in output
    assert "BK-003 remains AVAILABLE at ART" in output
    assert "Loans: 2 | Transfers dispatched: 1 | Arrived: 1" in output

    assert ex_life.can_transition(
        ex_life.LoanState.AVAILABLE, ex_life.LoanState.RESERVED
    )
    assert not ex_life.can_transition(
        ex_life.LoanState.IN_TRANSIT, ex_life.LoanState.LOANED
    )
    assert ex_comp.compose_catalog_listing(
        [
            ex_comp.CatalogItem("2", "Beta"),
            ex_comp.CatalogItem("1", "Alpha"),
        ]
    ) == ["1: Alpha", "2: Beta"]

    with pytest.raises(OSError):
        ex_bug.trigger_domain_json_leak_bug(tmp_path)

    with pytest.raises(AssertionError, match="stranded IN_TRANSIT"):
        ex_bug.trigger_unrolled_transfer_bug()
