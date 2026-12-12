"""Pytest verification suite for Book 2, Chapter 9 (Template & BinSearch)."""

from __future__ import annotations

import bisect
import importlib.util
import math
import sys
from pathlib import Path

import pytest

CH09_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = CH09_DIR / "project"
EXAMPLES_DIR = CH09_DIR / "examples"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


pipe_mod = load_module(PROJECT_DIR / "search_pipeline.py", "b02_c09_pipeline")
m1 = load_module(PROJECT_DIR / "m1_binary_search.py", "b02_c09_m1")
m2 = load_module(PROJECT_DIR / "m2_template_pipeline.py", "b02_c09_m2")
m3 = load_module(PROJECT_DIR / "m3_concrete_pipelines.py", "b02_c09_m3")
ex_dup = load_module(
    EXAMPLES_DIR / "duplicated_pipelines.py", "b02_c09_duplicated"
)
ex_abc = load_module(
    EXAMPLES_DIR / "abc_vs_injected_callables.py", "b02_c09_abc_vs_fn"
)
ex_bisect = load_module(
    EXAMPLES_DIR / "bisect_comparison.py", "b02_c09_bisect"
)
ex_bug = load_module(
    EXAMPLES_DIR / "errors" / "binary_search_off_by_one_bug.py", "b02_c09_bug"
)


@pytest.mark.parametrize(
    ("seq", "target", "expected_idx"),
    [
        ([], 10, None),
        ([42], 42, 0),
        ([42], 10, None),
        ([10, 20, 30, 40, 50], 10, 0),
        ([10, 20, 30, 40, 50], 50, 4),
        ([10, 20, 30, 40, 50], 30, 2),
        ([10, 20, 30, 40, 50], 25, None),
    ],
)
def test_binary_search_exact_boundaries(
    seq: list[int], target: int, expected_idx: int | None
) -> None:
    outcome = pipe_mod.binary_search(seq, target)
    assert outcome.index == expected_idx
    assert outcome.found is (expected_idx is not None)


def test_binary_search_logarithmic_step_bound() -> None:
    size = 1024
    data = list(range(size))
    max_allowed = math.floor(math.log2(size)) + 1  # 11 steps max!
    for probe in (0, 511, 1023, -1, 2000):
        outcome = pipe_mod.binary_search(data, probe)
        assert outcome.steps <= max_allowed


def test_lower_bound_matches_stdlib_bisect_left_everywhere() -> None:
    prices = [1200, 1800, 2400, 2400, 3100, 4500]
    for query in (500, 1200, 2400, 2500, 4500, 9999):
        assert pipe_mod.verify_bisect_parity(prices, query) is True
        lb = pipe_mod.lower_bound(prices, query)
        bl = bisect.bisect_left(prices, query)
        assert lb.index == (bl if bl < len(prices) else None)


def test_template_pipelines_and_unsorted_guard() -> None:
    catalog = pipe_mod.build_campus_catalog()
    isbn_pipe = pipe_mod.BookIsbnSearchPipeline(catalog)
    hit = isbn_pipe.run("978-079")
    assert hit.outcome.found is True
    assert hit.matched_record is not None
    assert hit.matched_record.title == "Operating Systems"
    assert len(isbn_pipe.hook_events) == 1

    price_pipe = pipe_mod.PriceThresholdPipeline(catalog)
    found_price = price_pipe.run(3_500)
    assert found_price.matched_record is not None
    assert found_price.matched_record.price_yen == 3_800

    none_above = price_pipe.run(9_999)
    assert none_above.outcome.found is False
    assert none_above.matched_record is None

    # Unsorted input MUST be caught by the template's invariant precondition!
    unsorted = list(reversed(catalog))
    bad_pipe = pipe_mod.BookIsbnSearchPipeline(unsorted)
    with pytest.raises(pipe_mod.UnsortedCatalogError):
        bad_pipe.run("978-010")


def test_examples_and_milestones() -> None:
    assert m1.binary_search([1, 3, 5], 5).index == 2
    assert "execute_search" in m2.CatalogReportPipeline.__abstractmethods__
    sample = [
        m3.BookRecord("978-01", "A", "S1", 1000),
        m3.BookRecord("978-02", "B", "S2", 2000),
    ]
    assert m3.BookIsbnSearchPipeline(sample).run("978-02").outcome.index == 1

    assert "not found" in ex_dup.run_price_lookup([3200, 1500, 2400], 3200)
    assert ex_abc.CsvExport().run([3, 1, 2]) == "1,2,3"
    assert (
        ex_abc.run_composed_export(
            [3, 1, 2], lambda xs: "-".join(map(str, xs))
        )
        == "1-2-3"
    )
    assert ex_bisect.exact_search_with_bisect([10, 20, 30], 20) == 1


def test_debugging_lab_reproduces_off_by_one_and_infinite_loop() -> None:
    data = [10, 20, 30, 40, 50]
    # Bug 1: `while low < high:` silently misses 50 (the final element)!
    assert ex_bug.buggy_misses_last_element(data, 50) is None
    assert ex_bug.buggy_misses_last_element([42], 42) is None

    # Bug 2: `high = mid` under `while low <= high:` loops forever on miss!
    with pytest.raises(RuntimeError, match="Infinite loop"):
        ex_bug.buggy_infinite_loop_search(data, 5)
