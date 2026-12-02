"""Pytest verification suite for Book 1, Chapter 3 (examples & project)."""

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


membership = load_module(PROJECT_DIR / "membership.py", "b01_c03_membership")
m1 = load_module(PROJECT_DIR / "m1_card_core.py", "b01_c03_m1")
m2 = load_module(PROJECT_DIR / "m2_alt_constructors.py", "b01_c03_m2")
ex_bound = load_module(
    EXAMPLES_DIR / "bound_method_anatomy.py", "b01_c03_ex_bound"
)
ex_cls = load_module(
    EXAMPLES_DIR / "classmethod_constructors.py", "b01_c03_ex_cls"
)
ex_static = load_module(
    EXAMPLES_DIR / "staticmethod_vs_module_fn.py", "b01_c03_ex_static"
)
ex_cnt = load_module(EXAMPLES_DIR / "counter_vs_scan.py", "b01_c03_ex_cnt")
ex_bug = load_module(
    EXAMPLES_DIR / "errors" / "classmethod_pitfalls_bug.py", "b01_c03_ex_bug"
)


def test_borrow_return_and_quota_exhaustion() -> None:
    card = membership.LibraryCard("lib-101", "Hana Sato", max_books=2)
    assert card.card_id == "LIB-101"
    assert card.remaining_quota() == 2

    card.borrow("py-101")
    card.borrow("oop-202")
    assert card.active_count() == 2
    assert card.remaining_quota() == 0
    assert card.lifetime_checkouts == 2
    assert card.has_borrowed("PY-101") is True

    with pytest.raises(ValueError, match="quota"):
        card.borrow("SQL-303")

    card.return_book("py-101")
    assert card.active_count() == 1
    assert card.lifetime_checkouts == 2


def test_duplicate_borrow_and_invalid_return_raise() -> None:
    card = membership.LibraryCard("LIB-102", "Kenji Mori")
    card.borrow("NET-110")

    with pytest.raises(ValueError, match="already checked out"):
        card.borrow("net-110")

    with pytest.raises(ValueError, match="not checked out"):
        card.return_book("UNKNOWN-99")


def test_classmethod_constructors_preserve_subclass_type() -> None:
    adult = membership.LibraryCard.from_dict(
        {"card_id": "LIB-101", "member_name": "Hana Sato", "max_books": 4}
    )
    junior_csv = membership.JuniorLibraryCard.from_csv_line(
        "LIB-203, Sora Ito"
    )
    junior_dict = membership.JuniorLibraryCard.from_dict(
        {"card_id": "LIB-204", "member_name": "Mei Lin"}
    )

    assert type(adult) is membership.LibraryCard
    assert adult.max_books == 4

    assert type(junior_csv) is membership.JuniorLibraryCard
    assert junior_csv.max_books == 2

    assert type(junior_dict) is membership.JuniorLibraryCard
    assert junior_dict.max_books == 2


@pytest.mark.parametrize(
    "bad_line",
    ["LIB-101", "LIB-101, Hana, 3, EXTRA", "LIB-101, Hana, not-an-int"],
)
def test_invalid_csv_lines_raise_value_error(bad_line: str) -> None:
    with pytest.raises(ValueError):
        membership.LibraryCard.from_csv_line(bad_line)


def test_circulation_report_and_total_active_loans() -> None:
    c1 = membership.LibraryCard("LIB-101", "Hana Sato")
    c2 = membership.JuniorLibraryCard("LIB-203", "Sora Ito")
    c1.borrow("PY-101")
    c2.borrow("KID-001")
    c2.borrow("KID-002")

    assert membership.total_active_loans([c1, c2]) == 3
    report = membership.render_circulation_report([c1, c2])
    assert "Hana Sato" in report
    assert "ACTIVE LOANS: 3" in report


def test_bound_method_and_other_examples() -> None:
    card = ex_bound.LibraryCard("LIB-101", "Hana Sato")
    bound = card.borrow
    assert bound.__self__ is card
    assert bound.__func__ is ex_bound.LibraryCard.borrow
    bound("PY-001")
    assert card.borrowed == ["PY-001"]

    jr = ex_cls.JuniorLibraryCard.from_csv_line("LIB-202, Sora Ito")
    assert isinstance(jr, ex_cls.JuniorLibraryCard)
    assert jr.max_books == 2

    assert ex_static.normalize_book_code(" py 101 ") == "PY-101"
    assert ex_static.LibraryPolicy.is_valid_card_id("LIB-101") is True
    assert ex_static.ResearchLibraryPolicy.is_valid_card_id("RES-901") is True

    log_card = ex_cnt.EventLogCard("LIB-101")
    fast_card = ex_cnt.TrackedLoanCard("LIB-101")
    log_card.borrow("A")
    fast_card.borrow("A")
    assert log_card.active_loan_count() == fast_card.active_loan_count() == 1

    # Milestones
    c_m1 = m1.LibraryCard("LIB-1", "Hana")
    c_m1.borrow("B-1")
    assert c_m1.remaining_quota() == 2

    c_m2 = m2.JuniorLibraryCard.from_csv_line("LIB-2, Sora")
    assert type(c_m2) is m2.JuniorLibraryCard


def test_debugging_lab_classmethod_bugs() -> None:
    with pytest.raises(TypeError):
        ex_bug.trigger_missing_cls_bug()

    with pytest.raises(AssertionError, match="Expected JuniorCard"):
        ex_bug.trigger_hardcoded_class_bug()
