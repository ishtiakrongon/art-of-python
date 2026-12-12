"""Pytest verification suite for Book 2, Chapter 5 (Strategy & Sorting)."""

from __future__ import annotations

import importlib.util
import sys
from dataclasses import dataclass
from pathlib import Path

import pytest

CH05_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = CH05_DIR / "project"
EXAMPLES_DIR = CH05_DIR / "examples"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


engine_mod = load_module(PROJECT_DIR / "sorting_engine.py", "b02_c05_engine")
m1 = load_module(PROJECT_DIR / "m1_protocol_and_insertion.py", "b02_c05_m1")
m2 = load_module(PROJECT_DIR / "m2_merge_and_quick.py", "b02_c05_m2")
m3 = load_module(PROJECT_DIR / "m3_timsort_and_engine.py", "b02_c05_m3")
ex_rigid = load_module(EXAMPLES_DIR / "rigid_inheritance.py", "b02_c05_rigid")
ex_call = load_module(
    EXAMPLES_DIR / "callable_vs_protocol.py", "b02_c05_callable"
)
ex_stable = load_module(EXAMPLES_DIR / "stability_demo.py", "b02_c05_stable")
ex_bug = load_module(
    EXAMPLES_DIR / "errors" / "naive_quicksort_bug.py", "b02_c05_bug"
)


@dataclass(frozen=True, slots=True)
class TaggedItem:
    key: int
    tag: str

    def __lt__(self, other: TaggedItem) -> bool:
        return self.key < other.key


@pytest.mark.parametrize(
    "sample",
    [
        [],
        [7],
        [3, 1, 2],
        [5, 4, 3, 2, 1],
        [4, 2, 4, 1, 2, 4, 0],
        list(range(60)),
    ],
)
def test_all_strategies_produce_exact_sorted_output(
    sample: list[int],
) -> None:
    expected = tuple(sorted(sample))
    strategies = [
        engine_mod.InsertionSortStrategy(),
        engine_mod.MergeSortStrategy(),
        engine_mod.QuickSortStrategy(),
        engine_mod.TimsortStrategy(),
    ]
    for strategy in strategies:
        result = strategy.sort(sample)
        assert result.items == expected


def test_stable_strategies_preserve_tie_order() -> None:
    items = [
        TaggedItem(2, "first-2"),
        TaggedItem(1, "first-1"),
        TaggedItem(2, "second-2"),
        TaggedItem(1, "second-1"),
        TaggedItem(2, "third-2"),
    ]
    for strategy in (
        engine_mod.InsertionSortStrategy(),
        engine_mod.MergeSortStrategy(),
        engine_mod.TimsortStrategy(),
    ):
        tags = [x.tag for x in strategy.sort(items).items]
        assert tags == [
            "first-1",
            "second-1",
            "first-2",
            "second-2",
            "third-2",
        ]


def test_insertion_and_timsort_excel_on_nearly_sorted_input() -> None:
    fixtures = engine_mod.build_default_fixtures(size=120)
    nearly = fixtures["nearly_sorted"]
    reversed_data = fixtures["reversed"]

    ins_nearly = engine_mod.InsertionSortStrategy().sort(nearly)
    ins_rev = engine_mod.InsertionSortStrategy().sort(reversed_data)
    tim_rev = engine_mod.TimsortStrategy().sort(reversed_data)

    assert ins_nearly.comparisons < 200
    assert ins_rev.comparisons == (120 * 119) // 2
    # Timsort detects the descending run and reverses it in n - 1 comparisons!
    assert tim_rev.comparisons == 119


def test_engine_runtime_swap_and_benchmark_runner() -> None:
    engine = engine_mod.SortingEngine(engine_mod.InsertionSortStrategy())
    assert engine.strategy_name == "InsertionSort"
    engine.set_strategy(engine_mod.QuickSortStrategy())
    assert engine.strategy_name == "QuickSort"
    assert engine.run([3, 1, 2]).items == (1, 2, 3)

    runner = engine_mod.BenchmarkRunner(
        [
            engine_mod.InsertionSortStrategy(),
            engine_mod.MergeSortStrategy(),
            engine_mod.QuickSortStrategy(),
            engine_mod.TimsortStrategy(),
        ]
    )
    rows = runner.run_suite(engine_mod.build_default_fixtures(size=40))
    assert len(rows) == 16
    assert all(row.verified for row in rows)
    report = runner.render_report(rows)
    assert "InsertionSort" in report
    assert "Timsort" in report

    with pytest.raises(ValueError):
        engine_mod.BenchmarkRunner([])


def test_examples_and_milestones() -> None:
    assert m1.InsertionSortStrategy().sort([4, 1, 3]).items == (1, 3, 4)
    assert m2.MergeSortStrategy().sort([4, 1, 3]).items == (1, 3, 4)
    assert m2.QuickSortStrategy().sort([4, 1, 3]).items == (1, 3, 4)
    assert m3.TimsortStrategy().sort([4, 1, 3]).items == (1, 3, 4)

    raw = [82, 95, 74, 91, 88]
    assert ex_call.publish_leaderboard(raw, ex_call.TopKPolicy(3)) == [
        95,
        91,
        88,
    ]
    bookings = [
        ex_rigid.Booking("BK-2", 15, 20000),
        ex_rigid.Booking("BK-1", 14, 18000),
    ]
    ordered = ex_rigid.export_sorted_bookings(bookings, "insertion_by_hour")
    assert [b.booking_id for b in ordered] == ["BK-1", "BK-2"]

    room_bookings = [
        ex_stable.RoomBooking("BK-01", 15, "Hana"),
        ex_stable.RoomBooking("BK-02", 14, "Kenji"),
        ex_stable.RoomBooking("BK-03", 15, "Yuki"),
    ]
    stable_ids = [
        b.booking_id
        for b in ex_stable.stable_merge_sort_by_hour(room_bookings)
    ]
    assert stable_ids == ["BK-02", "BK-01", "BK-03"]


def test_debugging_lab_naive_quicksort_hits_recursion_error() -> None:
    with pytest.raises(RecursionError):
        ex_bug.trigger_recursion_blowup()
