"""Pytest verification suite for Book 2, Chapter 14."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

CH14_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = CH14_DIR / "project"
EXAMPLES_DIR = CH14_DIR / "examples"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


bm = load_module(PROJECT_DIR / "booking_mvp.py", "b02_c14_booking_mvp")
m1 = load_module(PROJECT_DIR / "m1_booking_model_observer.py", "b02_c14_m1")
m2 = load_module(PROJECT_DIR / "m2_passive_view_protocol.py", "b02_c14_m2")
m3 = load_module(PROJECT_DIR / "m3_presenter_and_strategy.py", "b02_c14_m3")
ex_mvp = load_module(EXAMPLES_DIR / "compound_mvp_mini.py", "b02_c14_ex_mvp")
ex_pf = load_module(
    EXAMPLES_DIR / "pattern_fever_before_after.py", "b02_c14_ex_pf"
)
ex_bug = load_module(
    EXAMPLES_DIR / "errors" / "fat_view_anti_pattern_bug.py",
    "b02_c14_ex_bug",
)


def test_presenter_drives_model_and_recording_view_without_io() -> None:
    model = bm.BookingModel(
        [bm.RoomOffer("201", 12_000), bm.RoomOffer("305", 20_000)]
    )
    view = bm.RecordingTestView()
    presenter = bm.BookingPresenter(model, view, bm.StandardPricing())

    presenter.on_book("201", "Hana Sato", nights=2)
    assert len(view.snapshots) == 1
    assert view.snapshots[-1].total_revenue_yen == 24_000
    assert [r.room_code for r in view.snapshots[-1].available_rooms] == [
        "305"
    ]
    assert "Confirmed 201" in view.messages[-1]
    assert view.errors == []


def test_presenter_swaps_pricing_strategy_and_handles_errors() -> None:
    model = bm.BookingModel([bm.RoomOffer("201", 10_000)])
    view = bm.RecordingTestView()
    presenter = bm.BookingPresenter(
        model, view, bm.WeekendSurchargePricing(surcharge_percent=20)
    )

    presenter.on_book("201", "Aoi Ito", nights=2)
    assert view.snapshots[-1].total_revenue_yen == 24_000

    # Double-booking reports error to passive view without crashing
    presenter.on_book("201", "Kenji", nights=1)
    assert len(view.errors) == 1
    assert "already booked" in view.errors[0]

    # Blank guest & unknown room reported cleanly
    presenter.on_book("999", "Kenji", nights=1)
    assert "Unknown room" in view.errors[-1]


def test_cancel_restores_room_availability_and_notifies_observer() -> None:
    model = bm.BookingModel([bm.RoomOffer("201", 12_000)])
    view = bm.RecordingTestView()
    presenter = bm.BookingPresenter(model, view, bm.StandardPricing())

    presenter.on_book("201", "Hana Sato", nights=1)
    assert view.snapshots[-1].available_rooms == ()

    presenter.on_cancel("201")
    assert len(view.snapshots[-1].available_rooms) == 1
    assert view.snapshots[-1].total_revenue_yen == 0
    assert "Cancelled 201" in view.messages[-1]

    presenter.on_cancel("201")
    assert "No active booking" in view.errors[-1]


def test_examples_and_milestones() -> None:
    c_model = ex_mvp.CounterModel()
    c_view = ex_mvp.RecordingView()
    c_pres = ex_mvp.CounterPresenter(c_model, c_view, lambda n: n)
    c_pres.on_add_party(4)
    assert c_view.snapshots[-1].count == 4

    assert ex_pf.format_welcome("  Hana ") == "Welcome, Hana!"
    with pytest.raises(ValueError, match="blank"):
        ex_pf.format_welcome("   ")

    m1_model = m1.BookingModel([m1.RoomOffer("101", 9_000)])
    m1_model.create_booking("101", "Yuki", 1, 9_000)
    assert m1_model.snapshot().total_revenue_yen == 9_000

    v2 = m2.RecordingTestView()
    v2.show_message("ready")
    assert v2.messages == ["ready"]

    m3_model = m3.BookingModel([m3.RoomOffer("101", 10_000)])
    m3_view = bm.RecordingTestView()
    m3.BookingPresenter(m3_model, m3_view, m3.StandardPricing()).on_book(
        "101", "Ren", 2
    )
    assert m3_view.snapshots[-1].total_revenue_yen == 20_000


def test_debugging_lab_fat_view_stdout_test_breaks_on_copy_edit() -> None:
    with pytest.raises(AssertionError, match="Brittle stdout-scraping test"):
        ex_bug.trigger_bug()
