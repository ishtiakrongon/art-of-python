"""Pytest acceptance & specification suite for Book II, Chapter 1."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

CH01_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = CH01_DIR / "project"
EXAMPLES_DIR = CH01_DIR / "examples"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


rs = load_module(PROJECT_DIR / "room_service.py", "b02_c01_room_service")
m1 = load_module(PROJECT_DIR / "m1_menu_and_order.py", "b02_c01_m1")
m2 = load_module(PROJECT_DIR / "m2_preconditions.py", "b02_c01_m2")
m3 = load_module(PROJECT_DIR / "m3_minimum_and_receipt.py", "b02_c01_m3")
ex_naive = load_module(
    EXAMPLES_DIR / "vague_request_script.py", "b02_c01_ex_naive"
)
ex_errors = load_module(
    EXAMPLES_DIR / "typed_error_paths.py", "b02_c01_ex_errors"
)
ex_spec = load_module(
    EXAMPLES_DIR / "executable_spec_demo.py", "b02_c01_ex_spec"
)
ex_bug = load_module(
    EXAMPLES_DIR / "errors" / "silent_zero_order_bug.py", "b02_c01_ex_bug"
)


def build_service():
    menu = {
        "RMN": rs.MenuItem("RMN", "Yuzu Shio Ramen", 1600),
        "MTC": rs.MenuItem("MTC", "Iced Matcha", 650),
        "GYZ": rs.MenuItem("GYZ", "Crispy Gyoza (6pc)", 850),
        "SHT": rs.MenuItem("SHT", "Matcha Shortcake", 900, available=False),
    }
    return rs.RoomServiceUseCase(menu=menu, occupied_rooms={"402", "510"})


def test_fr1_happy_path_with_standard_delivery_fee() -> None:
    service = build_service()
    order = service.place_order("402", [("RMN", 1), ("MTC", 2)], hour_24=20)
    assert order.order_id == "RS-0001"
    assert order.subtotal_yen == 2900
    assert order.delivery_fee_yen == 300
    assert order.total_yen == 3200
    assert order.status is rs.OrderStatus.ACCEPTED


def test_fr2_free_delivery_at_exact_threshold_and_duplicate_merge() -> None:
    service = build_service()
    order = service.place_order(
        "510", [("RMN", 1), ("RMN", 1), ("GYZ", 1)], hour_24=21
    )
    assert len(order.lines) == 2
    assert order.subtotal_yen == 4050
    assert order.delivery_fee_yen == 0
    assert order.total_yen == 4050


@pytest.mark.parametrize("bad_hour", [0, 5, 23])
def test_fr3_quiet_hours_cutoff_rejected(bad_hour: int) -> None:
    service = build_service()
    with pytest.raises(rs.QuietHoursError):
        service.place_order("402", [("RMN", 1)], hour_24=bad_hour)
    assert service.active_orders_for_room("402") == []


def test_fr4_invalid_room_and_unavailable_item_rejected() -> None:
    service = build_service()
    with pytest.raises(rs.InvalidRoomError):
        service.place_order("999", [("RMN", 1)], hour_24=18)

    with pytest.raises(rs.ItemUnavailableError):
        service.place_order("402", [("SHT", 2)], hour_24=18)

    with pytest.raises(rs.ItemUnavailableError):
        service.place_order("402", [("UNKNOWN", 1)], hour_24=18)


def test_fr5_minimum_order_invariant_and_zero_quantity_rejected() -> None:
    service = build_service()
    with pytest.raises(rs.MinimumOrderError):
        service.place_order("402", [("MTC", 1)], hour_24=12)

    with pytest.raises(ValueError, match="at least 1"):
        service.place_order("402", [("RMN", 0)], hour_24=12)

    with pytest.raises(ValueError, match="at least one item"):
        service.place_order("402", [], hour_24=12)


def test_fr6_cancel_order_idempotent_and_unknown_rejected() -> None:
    service = build_service()
    order = service.place_order("402", [("RMN", 1)], hour_24=14)
    assert len(service.active_orders_for_room("402")) == 1

    cancelled = service.cancel_order(order.order_id)
    assert cancelled.status is rs.OrderStatus.CANCELLED
    assert service.active_orders_for_room("402") == []
    # Idempotent second cancellation
    assert service.cancel_order(order.order_id) == cancelled

    with pytest.raises(rs.OrderNotFoundError):
        service.cancel_order("RS-9999")


def test_receipt_rendering_and_milestones_and_examples() -> None:
    service = build_service()
    order = service.place_order("402", [("RMN", 1), ("MTC", 2)], hour_24=20)
    receipt = rs.render_order_receipt(order)
    assert "RS-0001" in receipt
    assert "¥  3,200" in receipt

    # Milestones
    item1 = m1.MenuItem("RMN", "Yuzu Shio Ramen", 1600)
    ord1 = m1.RoomOrder("RS-0001", "402", (m1.OrderLine(item1, 1),))
    assert ord1.subtotal_yen == 1600

    svc2 = m2.RoomServiceUseCase(
        {"RMN": m2.MenuItem("RMN", "Ramen", 1600)}, {"402"}
    )
    assert svc2.place_order("402", [("RMN", 1)], 19).subtotal_yen == 1600

    svc3 = m3.RoomServiceUseCase(
        {"RMN": m3.MenuItem("RMN", "Ramen", 1600)}, {"402"}
    )
    ord3 = svc3.place_order("402", [("RMN", 1)], 19)
    assert ord3.total_yen == 1900
    assert "ROOM SERVICE RECEIPT" in m3.render_order_receipt(ord3)

    # Examples
    assert (
        ex_naive.place_order_naive("", {"ramen": 1600}, [("ramen", 0)])[
            "total_yen"
        ]
        == 0
    )
    ex_errors.validate_order_window(12)
    with pytest.raises(ex_errors.QuietHoursError):
        ex_errors.validate_order_window(23)

    summary = ex_spec.evaluate_request(
        ex_spec.OrderRequest("402", "RAMEN", 1, 19),
        {"RAMEN": 1600},
        {"402"},
    )
    assert summary.total_yen == 1600


def test_debugging_lab_silent_zero_order_bug() -> None:
    with pytest.raises(AssertionError, match="accepted ¥0 order"):
        ex_bug.trigger_bug()
