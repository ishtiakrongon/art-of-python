"""Pytest characterization & unit suite for Book II, Chapter 3."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

CH03_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = CH03_DIR / "project"
EXAMPLES_DIR = CH03_DIR / "examples"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


cb = load_module(PROJECT_DIR / "cinema_booking.py", "b02_c03_cinema_booking")
m1 = load_module(PROJECT_DIR / "m1_legacy_cinema.py", "b02_c03_m1")
m2 = load_module(PROJECT_DIR / "m2_seat_map_expert.py", "b02_c03_m2")
m3 = load_module(PROJECT_DIR / "m3_pricing_protocol.py", "b02_c03_m3")
ex_god = load_module(
    EXAMPLES_DIR / "god_controller_before.py", "b02_c03_ex_god"
)
ex_grasp = load_module(
    EXAMPLES_DIR / "grasp_expert_after.py", "b02_c03_ex_grasp"
)
ex_solid = load_module(
    EXAMPLES_DIR / "solid_pricing_protocols.py", "b02_c03_ex_solid"
)
ex_bug = load_module(
    EXAMPLES_DIR / "errors" / "partial_mutation_lsp_bug.py", "b02_c03_ex_bug"
)


class NegativePricingViolation:
    def quote_total_yen(self, base_price_yen: int, seat_count: int) -> int:
        return -100


class ExplodingPricingPolicy:
    def quote_total_yen(self, base_price_yen: int, seat_count: int) -> int:
        raise RuntimeError("Promo gateway offline")


def test_characterization_parity_legacy_vs_refactored() -> None:
    # Legacy baseline
    legacy = m1.LegacyCinemaManager()
    legacy.register_screening("SC-1", ["A1", "A2", "A3", "B1", "B2"], 1800)
    legacy_total = legacy.book_seats("SC-1", ["A1", "A2"], is_matinee=True)

    # Refactored SOLID/GRASP controller
    ctrl = cb.ReservationController()
    sc = cb.Screening(
        "SC-1",
        "Tokyo Driftwood",
        1800,
        cb.SeatMap({"A1", "A2", "A3", "B1", "B2"}),
    )
    ctrl.register_screening(sc)
    booking = ctrl.reserve("SC-1", "Hana", ["A1", "A2"], cb.MatineePricing())

    assert booking.total_yen == legacy_total == 2800
    assert sc.seat_map.available_count == legacy.remaining_count("SC-1") == 3


def test_seat_map_invariants_and_capacity() -> None:
    sm = cb.SeatMap({"A1", "A2", "A3"})
    assert sm.capacity == 3
    assert sm.available_count == 3

    with pytest.raises(cb.SeatUnavailableError, match="Duplicate"):
        sm.validate_batch(["A1", "A1"])
    with pytest.raises(cb.SeatUnavailableError, match="Unknown"):
        sm.validate_batch(["Z9"])

    sm.commit(("A1", "A2"))
    assert sm.reserved_count == 2
    assert sm.available_count == 1
    assert sm.available_seats() == ["A3"]

    with pytest.raises(cb.SeatUnavailableError, match="already reserved"):
        sm.validate_batch(["A2"])


def test_ocp_custom_pricing_without_editing_controller() -> None:
    class HalfPriceWednesday:
        def quote_total_yen(
            self, base_price_yen: int, seat_count: int
        ) -> int:
            return (base_price_yen // 2) * seat_count

    ctrl = cb.ReservationController()
    sc = cb.Screening(
        "SC-2", "Midnight Ramen", 2000, cb.SeatMap({"A1", "A2"})
    )
    ctrl.register_screening(sc)

    booking = ctrl.reserve("SC-2", "Yuki", ["A1", "A2"], HalfPriceWednesday())
    assert booking.total_yen == 2000
    assert "SOLD OUT" in cb.render_seat_summary(sc)


def test_atomic_rollback_when_pricing_fails_or_violates_lsp() -> None:
    ctrl = cb.ReservationController()
    sc = cb.Screening("SC-3", "Neon Harbor", 1800, cb.SeatMap({"A1", "A2"}))
    ctrl.register_screening(sc)

    with pytest.raises(cb.InvalidPricingError):
        ctrl.reserve("SC-3", "Hana", ["A1"], NegativePricingViolation())
    assert sc.seat_map.reserved_count == 0
    assert ctrl.bookings() == ()

    with pytest.raises(RuntimeError, match="offline"):
        ctrl.reserve("SC-3", "Hana", ["A1"], ExplodingPricingPolicy())
    assert sc.seat_map.reserved_count == 0
    assert ctrl.bookings() == ()


def test_examples_and_milestones() -> None:
    mgr = ex_god.CinemaManager()
    mgr.add_screening("SC-1", "Film", ["A1", "A2"], 1800)
    assert mgr.book("SC-1", "Hana", ["A1"], tier="vip") == 2400

    hall = ex_grasp.SeatMap({"A1", "A2"})
    assert hall.reserve(["A1"]) == ("A1",)
    assert hall.available_count == 1

    assert "¥2,600" in ex_solid.format_quote(
        1800, 2, ex_solid.StudentDiscountPricing(500)
    )
    assert ex_solid.vip_surcharge_pricing(1800, 2) == 4800

    sm2 = m2.SeatMap({"A1", "A2"})
    sm2.commit_reservation(("A1",))
    assert sm2.is_available("A2") is True

    assert m3.StandardPricing().quote_total_yen(1800, 2) == 3600
    assert m3.VipPricing().quote_total_yen(1800, 2) == 4800


def test_debugging_lab_partial_mutation_leaks_ghost_seats() -> None:
    with pytest.raises(AssertionError, match="Ghost seats leaked"):
        ex_bug.trigger_bug()
