"""Pytest verification suite for Book II, Chapter 2."""

from __future__ import annotations

import importlib.util
import sys
from datetime import date
from pathlib import Path

import pytest

CH02_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = CH02_DIR / "project"
EXAMPLES_DIR = CH02_DIR / "examples"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


cd = load_module(PROJECT_DIR / "catalog_domain.py", "b02_c02_catalog_domain")
m1 = load_module(PROJECT_DIR / "m1_isbn_value_object.py", "b02_c02_m1")
m2 = load_module(PROJECT_DIR / "m2_title_and_copies.py", "b02_c02_m2")
m3 = load_module(PROJECT_DIR / "m3_member_and_loans.py", "b02_c02_m3")
ex_isbn = load_module(
    EXAMPLES_DIR / "value_object_isbn.py", "b02_c02_ex_isbn"
)
ex_ev = load_module(EXAMPLES_DIR / "entity_vs_value_demo.py", "b02_c02_ex_ev")
ex_seq = load_module(
    EXAMPLES_DIR / "checkout_sequence_demo.py", "b02_c02_ex_seq"
)
ex_bug = load_module(
    EXAMPLES_DIR / "errors" / "merged_title_copy_bug.py", "b02_c02_ex_bug"
)


def test_isbn_value_object_normalization_and_checksum() -> None:
    hyphenated = cd.Isbn("978-4-000-00101-4")
    compact = cd.Isbn("9784000001014")
    assert hyphenated == compact
    assert hash(hyphenated) == hash(compact)
    assert hyphenated.formatted() == "978-4-000-00101-4"

    with pytest.raises(ValueError, match="13 digits"):
        cd.Isbn("978-123")
    with pytest.raises(ValueError, match="checksum"):
        cd.Isbn("978-4-000-00101-9")


def test_entity_identity_vs_multiple_copies_same_isbn() -> None:
    catalog = cd.LibraryCatalog()
    isbn = cd.Isbn("978-4-000-00101-4")
    catalog.register_title(
        cd.BookTitle(isbn, "Systems Design in Python", "Aoi Takahashi")
    )
    c1 = cd.BookCopy("CP-A1", isbn, "CS-101")
    c2 = cd.BookCopy("CP-A2", isbn, "CS-101")
    assert c1 != c2

    catalog.register_copy(c1)
    catalog.register_copy(c2)
    catalog.register_member(cd.Member("M-101", "Hana Sato"))
    catalog.register_member(cd.Member("M-102", "Kenji Mori"))

    loan1 = catalog.checkout_copy("CP-A1", "M-101", date(2026, 4, 1))
    assert loan1.window.due_on == date(2026, 4, 15)
    assert [c.copy_id for c in catalog.available_copies(isbn)] == ["CP-A2"]

    loan2 = catalog.checkout_copy("CP-A2", "M-102", date(2026, 4, 2))
    assert loan2.copy_id == "CP-A2"
    assert catalog.available_copies(isbn) == []


def test_duplicate_copy_id_and_missing_title_guards() -> None:
    catalog = cd.LibraryCatalog()
    isbn = cd.Isbn("978-4-000-00202-8")

    with pytest.raises(cd.UnknownEntityError):
        catalog.register_copy(cd.BookCopy("CP-B1", isbn, "CS-204"))

    catalog.register_title(
        cd.BookTitle(isbn, "Practical Algorithms", "Kenji Watanabe")
    )
    catalog.register_copy(cd.BookCopy("CP-B1", isbn, "CS-204"))

    with pytest.raises(cd.DuplicateCopyError):
        catalog.register_copy(cd.BookCopy("CP-B1", isbn, "CS-204"))


def test_member_five_loan_cap_and_return_flow() -> None:
    catalog = cd.LibraryCatalog()
    isbn = cd.Isbn("978-4-000-00303-2")
    catalog.register_title(
        cd.BookTitle(isbn, "Clean Interfaces", "Ren Kobayashi")
    )
    catalog.register_member(cd.Member("M-200", "Yuki Tanaka"))
    for i in range(1, 7):
        catalog.register_copy(cd.BookCopy(f"CP-{i}", isbn, "CS-300"))

    for i in range(1, 6):
        catalog.checkout_copy(f"CP-{i}", "M-200", date(2026, 4, 1))

    with pytest.raises(cd.LoanLimitExceededError):
        catalog.checkout_copy("CP-6", "M-200", date(2026, 4, 1))

    # Copy CP-6 must remain available after failed checkout
    copy_6 = catalog.find_copy("CP-6")
    assert copy_6 is not None
    assert copy_6.status is cd.CopyStatus.AVAILABLE

    returned = catalog.return_copy("CP-1")
    assert returned.copy_id == "CP-1"
    # Now borrowing CP-6 succeeds
    catalog.checkout_copy("CP-6", "M-200", date(2026, 4, 3))


def test_milestones_and_examples() -> None:
    assert m1.CallNumber("cs", "402b").label() == "CS-402B"

    isbn2 = m2.Isbn("978-4-000-00101-4")
    c2 = m2.BookCopy("CP-1", isbn2, "CS-101")
    c2.mark_checked_out("M-1")
    assert c2.status is m2.CopyStatus.CHECKED_OUT
    c2.mark_returned()
    assert c2.status is m2.CopyStatus.AVAILABLE

    win = m3.LoanWindow.standard(date(2026, 4, 1))
    assert win.is_overdue(date(2026, 4, 16)) is True
    assert win.is_overdue(date(2026, 4, 15)) is False

    assert ex_isbn.Isbn("978-4-000-00101-4") == ex_isbn.Isbn("9784000001014")
    assert ex_ev.BookCopy("CP-1", "9784000001014") != ex_ev.BookCopy(
        "CP-2", "9784000001014"
    )
    msg = ex_seq.checkout_copy(ex_seq.Patron("M-1"), ex_seq.ShelfCopy("CP-1"))
    assert "CP-1" in msg


def test_debugging_lab_merged_title_copy_bug() -> None:
    with pytest.raises(ValueError, match="unavailable"):
        ex_bug.trigger_bug()
