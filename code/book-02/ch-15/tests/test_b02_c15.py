"""Pytest verification suite for Book II, Chapter 15."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

CH15_DIR = Path(__file__).resolve().parent.parent
EXAMPLES_DIR = CH15_DIR / "examples"
PROJECT_DIR = CH15_DIR / "project"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


ex_repo = load_module(
    EXAMPLES_DIR / "repository_protocol_demo.py", "b02_c15_ex_repo"
)
ex_uow = load_module(
    EXAMPLES_DIR / "uow_context_manager.py", "b02_c15_ex_uow"
)
ex_bug = load_module(
    EXAMPLES_DIR / "errors" / "partial_commit_bug.py", "b02_c15_ex_bug"
)
m1 = load_module(PROJECT_DIR / "m1_legacy_baseline.py", "b02_c15_m1")
m2 = load_module(PROJECT_DIR / "m2_repositories.py", "b02_c15_m2")
m3 = load_module(PROJECT_DIR / "m3_unit_of_work.py", "b02_c15_m3")
rescue = load_module(PROJECT_DIR / "booking_rescue.py", "b02_c15_rescue")


# ---------------------------------------------------------------------------
# 1. Characterization Tests Locking Legacy Behavior
# ---------------------------------------------------------------------------


def make_legacy_store():
    return {
        "rooms": {
            "STD": {"rate_yen": 12_000, "available": 2},
            "SUITE": {"rate_yen": 35_000, "available": 1},
        },
        "reservations": {},
        "audit": [],
    }


@pytest.mark.parametrize(
    ("room_code", "nights", "expected_yen"),
    [
        ("STD", 1, 12_000),
        ("STD", 2, 24_000),
        ("STD", 3, 32_400),  # 10% discount kicks in at >= 3 nights
        ("SUITE", 4, 126_000),
    ],
)
def test_characterization_legacy_and_rescued_pricing_parity(
    room_code: str, nights: int, expected_yen: int
) -> None:
    store = make_legacy_store()
    legacy_total = rescue.legacy_book_room(
        store, "RES-1", "  Hana Sato  ", room_code, nights
    )
    assert legacy_total == expected_yen
    assert store["reservations"]["RES-1"]["guest_name"] == "Hana Sato"

    rooms = rescue.InMemoryRoomRepository(
        [rescue.Room("STD", 12_000, 2), rescue.Room("SUITE", 35_000, 1)]
    )
    res_repo = rescue.InMemoryReservationRepository()
    uow = rescue.InMemoryUnitOfWork(rooms, res_repo)
    service = rescue.ReservationService(uow)

    rescued = service.book_room("RES-1", "  Hana Sato  ", room_code, nights)
    assert rescued.total_yen == legacy_total
    assert rescued.guest_name == "Hana Sato"
    assert uow.audit_log == store["audit"]
    room_after = rooms.get(room_code)
    assert room_after is not None
    assert (
        room_after.available_units == store["rooms"][room_code]["available"]
    )


def test_characterization_legacy_error_rules_match_rescued() -> None:
    store = make_legacy_store()
    rooms = rescue.InMemoryRoomRepository(
        [rescue.Room("STD", 12_000, 2), rescue.Room("SUITE", 35_000, 1)]
    )
    uow = rescue.InMemoryUnitOfWork(
        rooms, rescue.InMemoryReservationRepository()
    )
    service = rescue.ReservationService(uow)

    for bad_call in [
        ("RES-1", "   ", "STD", 1),
        ("RES-1", "Hana", "STD", 0),
        ("RES-1", "Hana", "MISSING", 1),
    ]:
        with pytest.raises(ValueError):
            rescue.legacy_book_room(store, *bad_call)
        with pytest.raises(ValueError):
            service.book_room(*bad_call)


# ---------------------------------------------------------------------------
# 2. Unit of Work Atomic Rollback Guarantees
# ---------------------------------------------------------------------------


def test_sold_out_room_rolls_back_reservation_write() -> None:
    rooms = rescue.InMemoryRoomRepository([rescue.Room("SUITE", 35_000, 0)])
    reservations = rescue.InMemoryReservationRepository()
    uow = rescue.InMemoryUnitOfWork(rooms, reservations)
    service = rescue.ReservationService(uow)

    with pytest.raises(rescue.RoomSoldOutError):
        service.book_room("RES-404", "Aoi Ito", "SUITE", 2)

    # Zero orphan reservations, zero audit lines, room stock unchanged
    assert reservations.get("RES-404") is None
    assert reservations.list_all() == []
    assert uow.audit_log == []
    suite = rooms.get("SUITE")
    assert suite is not None and suite.available_units == 0


def test_mid_transaction_crash_rolls_back_all_three_stores() -> None:
    rooms = rescue.InMemoryRoomRepository([rescue.Room("STD", 12_000, 2)])
    reservations = rescue.InMemoryReservationRepository()
    uow = rescue.InMemoryUnitOfWork(rooms, reservations)

    def simulate_crash(_reservation) -> None:
        raise RuntimeError("Confirmation email broker unreachable")

    service = rescue.ReservationService(uow, on_after_reserve=simulate_crash)

    with pytest.raises(RuntimeError, match="broker unreachable"):
        service.book_room("RES-999", "Kenji Mori", "STD", 2)

    # Every store restored atomically to entry snapshot!
    std = rooms.get("STD")
    assert std is not None and std.available_units == 2
    assert reservations.get("RES-999") is None
    assert uow.audit_log == []


def test_exiting_uow_without_commit_auto_rolls_back() -> None:
    rooms = rescue.InMemoryRoomRepository([rescue.Room("STD", 12_000, 2)])
    reservations = rescue.InMemoryReservationRepository()
    uow = rescue.InMemoryUnitOfWork(rooms, reservations)

    with uow:
        room = uow.rooms.get("STD")
        assert room is not None
        room.reserve_unit()
        uow.rooms.save(room)
        uow.reservations.add(
            rescue.Reservation("RES-NO-COMMIT", "Yuki", "STD", 1, 12_000)
        )
        # Deliberately omit uow.commit()!

    std = rooms.get("STD")
    assert std is not None and std.available_units == 2
    assert reservations.get("RES-NO-COMMIT") is None


def test_cancellation_and_duplicate_guards() -> None:
    rooms = rescue.InMemoryRoomRepository([rescue.Room("SUITE", 35_000, 1)])
    reservations = rescue.InMemoryReservationRepository()
    uow = rescue.InMemoryUnitOfWork(rooms, reservations)
    service = rescue.ReservationService(uow)

    service.book_room("RES-10", "Hana Sato", "SUITE", 1)
    with pytest.raises(rescue.DuplicateReservationError):
        service.book_room("RES-10", "Hana Sato", "SUITE", 1)

    cancelled = service.cancel_reservation("RES-10")
    assert cancelled.status == "CANCELLED"
    suite = rooms.get("SUITE")
    assert suite is not None and suite.available_units == 1

    with pytest.raises(rescue.BookingError, match="already cancelled"):
        service.cancel_reservation("RES-10")

    with pytest.raises(rescue.ReservationNotFoundError):
        service.cancel_reservation("RES-UNKNOWN")


# ---------------------------------------------------------------------------
# 3. Demo, Examples & Debugging Lab
# ---------------------------------------------------------------------------


def test_rescue_demo_and_examples() -> None:
    demo = rescue.run_rescue_demo()
    assert "RES-101" in demo
    assert "¥32,400" in demo
    assert "rolled back cleanly" in demo
    assert "STD: 1, SUITE: 1" in demo

    repo = ex_repo.InMemoryGuestRepository()
    ex_repo.register_vip_guest(repo, "G-1", "Hana Sato")
    assert len(repo.list_active()) == 1

    rooms_after, res_after = ex_uow.demo_uow_rollback()
    assert rooms_after == {"deluxe": 1}
    assert res_after == {}

    # Milestone files smoke checks
    store = make_legacy_store()
    assert m1.legacy_book_room(store, "M1", "Hana", "STD", 3) == 32_400
    assert m2.Room("STD", 12_000, 1).quote_stay(3) == 32_400
    m3_rooms = m3.InMemoryRoomRepository([m3.Room("STD", 12_000, 1)])
    m3_uow = m3.InMemoryUnitOfWork(
        m3_rooms, m3.InMemoryReservationRepository()
    )
    with m3_uow:
        m3_uow.commit()

    # Debugging Lab reproduces partial-commit corruption cleanly
    with pytest.raises(AssertionError, match="Partial commit detected"):
        ex_bug.trigger_partial_commit_bug()
