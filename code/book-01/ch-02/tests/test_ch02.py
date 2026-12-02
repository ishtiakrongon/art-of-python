"""Pytest verification suite for Book 1, Chapter 2 (examples & project)."""

from __future__ import annotations

import importlib.util
import sys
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


gradebook = load_module(PROJECT_DIR / "gradebook.py", "b01_c02_gradebook")
m1 = load_module(PROJECT_DIR / "m1_student_basic.py", "b01_c02_m1")
m2 = load_module(PROJECT_DIR / "m2_class_policy.py", "b01_c02_m2")
m3 = load_module(PROJECT_DIR / "m3_transcript.py", "b01_c02_m3")
ex_life = load_module(
    EXAMPLES_DIR / "lifecycle_new_vs_init.py", "b01_c02_ex_life"
)
ex_dict = load_module(EXAMPLES_DIR / "dict_inspection.py", "b01_c02_ex_dict")
ex_shadow = load_module(
    EXAMPLES_DIR / "shadowing_trap.py", "b01_c02_ex_shadow"
)
ex_scan = load_module(
    EXAMPLES_DIR / "scan_vs_maintained.py", "b01_c02_ex_scan"
)
ex_bug = load_module(
    EXAMPLES_DIR / "errors" / "mutable_class_attr_bug.py", "b01_c02_ex_bug"
)


def test_student_independent_score_lists() -> None:
    hana = gradebook.Student("Hana Sato", "S-101")
    kenji = gradebook.Student("Kenji Mori", "S-102")

    hana.add_score(95)
    assert hana.scores == [95]
    assert kenji.scores == []
    assert hana.scores is not kenji.scores


def test_empty_scores_guard_returns_none_and_na() -> None:
    yuki = gradebook.Student("Yuki Tanaka", "S-104")
    assert yuki.average() is None
    assert yuki.letter_grade() == "N/A"
    assert yuki.gpa() is None
    assert yuki.is_passing() is False


def test_grade_boundaries_and_gpa() -> None:
    s_a = gradebook.Student("Aoi", "S-01")
    s_a.add_score(90)
    assert s_a.letter_grade() == "A"
    assert s_a.gpa() == 4.0
    assert s_a.is_passing() is True

    s_d = gradebook.Student("Daiki", "S-02")
    s_d.add_score(60)
    assert s_d.letter_grade() == "D"
    assert s_d.gpa() == 1.0
    assert s_d.is_passing() is True

    s_f = gradebook.Student("Ren", "S-03")
    s_f.add_score(59)
    assert s_f.letter_grade() == "F"
    assert s_f.gpa() == 0.0
    assert s_f.is_passing() is False


def test_class_attribute_lookup_and_report() -> None:
    hana = gradebook.Student("Hana Sato", "S-101")
    for score in (94, 88, 91):
        hana.add_score(score)

    kenji = gradebook.Student("Kenji Mori", "S-102")
    for score in (68, 72, 70):
        kenji.add_score(score)

    yuki = gradebook.Student("Yuki Tanaka", "S-104")

    assert "passing_score" not in hana.__dict__
    assert "passing_score" in gradebook.Student.__dict__

    mean = gradebook.cohort_average([hana, kenji, yuki])
    assert mean is not None
    assert pytest.approx(mean, rel=1e-6) == 80.5
    assert gradebook.cohort_average([yuki]) is None
    assert gradebook.passing_count([hana, kenji, yuki]) == 2

    report = gradebook.render_transcript_report([hana, kenji, yuki])
    assert "SAKURA ACADEMY" in report
    assert "Hana Sato" in report
    assert "N/A" in report


@pytest.mark.parametrize(
    ("name", "student_id"),
    [("", "S-101"), ("   ", "S-101"), ("Hana", ""), ("Hana", "   ")],
)
def test_invalid_student_identity_raises_value_error(
    name: str, student_id: str
) -> None:
    with pytest.raises(ValueError):
        gradebook.Student(name, student_id)


@pytest.mark.parametrize("bad_score", [-1, 101, 250])
def test_out_of_range_score_raises_value_error(bad_score: int) -> None:
    hana = gradebook.Student("Hana Sato", "S-101")
    with pytest.raises(ValueError):
        hana.add_score(bad_score)


def test_examples_and_milestones() -> None:
    # Shadowing trap proves Hana keeps 70 while Kenji sees updated class 65
    ex_shadow.Student.passing_score = 60
    assert ex_shadow.demonstrate_shadowing() == (70, 65, 65)

    # Scan vs cached parity
    scan = ex_scan.ScanScoreBook()
    cached = ex_scan.CachedScoreBook()
    for val in (84, 90, 96):
        scan.add_score(val)
        cached.add_score(val)
    assert scan.average() == cached.average() == 90.0

    # Lifecycle & dict inspection
    traced = ex_life.TracedStudent("Hana Sato", "S-101")
    assert traced.__dict__ == {"name": "Hana Sato", "student_id": "S-101"}
    st = ex_dict.Student("Hana", "S-1")
    assert st.passing_score == 60

    # Milestones
    s1 = m1.Student("Hana", "S-1")
    s1.add_score(90)
    assert s1.average() == 90.0

    s2 = m2.Student("Hana", "S-1")
    assert s2.letter_grade() == "N/A"

    s3 = m3.Student("Hana", "S-1")
    s3.add_score(92)
    assert "GPA 4.0" in s3.format_line()


def test_debugging_lab_mutable_class_attr_leaks_across_instances() -> None:
    ex_bug.BrokenStudent.scores.clear()
    with pytest.raises(AssertionError, match="Shared class list leaked"):
        ex_bug.trigger_bug()
