"""Pytest verification suite for Book 1, Chapter 14 (examples & project)."""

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


inv = load_module(PROJECT_DIR / "inventory_stream.py", "b01_c14_inv")
m1 = load_module(PROJECT_DIR / "m1_managed_reader.py", "b01_c14_m1")
m2 = load_module(PROJECT_DIR / "m2_lazy_validator.py", "b01_c14_m2")
m3 = load_module(PROJECT_DIR / "m3_streaming_summary.py", "b01_c14_m3")
ex_iter = load_module(
    EXAMPLES_DIR / "iterable_vs_iterator.py", "b01_c14_ex_iter"
)
ex_pipe = load_module(
    EXAMPLES_DIR / "eager_vs_lazy_pipeline.py", "b01_c14_ex_pipe"
)
ex_cm = load_module(
    EXAMPLES_DIR / "context_manager_class.py", "b01_c14_ex_cm"
)
ex_deco = load_module(
    EXAMPLES_DIR / "contextmanager_decorator.py", "b01_c14_ex_deco"
)
ex_bug = load_module(
    EXAMPLES_DIR / "errors" / "stream_and_cm_bugs.py", "b01_c14_ex_bug"
)


def test_managed_csv_reader_closes_on_normal_and_error_exit(
    tmp_path: Path,
) -> None:
    csv_file = tmp_path / "items.csv"
    csv_file.write_text(
        "sku,name,category,quantity,unit_price_yen\n"
        "SKU-1,Mug,Kitchen,2,1800\n",
        encoding="utf-8",
    )

    reader = inv.ManagedCsvReader(csv_file)
    with reader as rows:
        collected = list(rows)
    assert len(collected) == 1
    assert reader.closed is True

    # Must ALSO close when an exception interrupts iteration
    reader_err = inv.ManagedCsvReader(csv_file)
    with pytest.raises(RuntimeError, match="boom"), reader_err as rows:
        _ = next(iter(rows))
        raise RuntimeError("boom")
    assert reader_err.closed is True


def test_summarize_inventory_streams_valid_and_skips_malformed(
    tmp_path: Path,
) -> None:
    csv_file = tmp_path / "warehouse.csv"
    csv_file.write_text(
        "sku,name,category,quantity,unit_price_yen\n"
        "sku-101,Ceramic Mug,Kitchen,12,1800\n"
        "sku-bad,Bad Qty,Coffee,NaN,1000\n"
        "sku-neg,Neg Price,Coffee,2,-500\n"
        "sku-204,House Roast,Coffee,10,1450\n"
        ",Blank SKU,Kitchen,1,500\n",
        encoding="utf-8",
    )

    summary = inv.summarize_inventory(csv_file)
    assert summary.valid_rows == 2
    assert len(summary.issues) == 3
    assert summary.total_units == 22
    assert summary.total_value_yen == (12 * 1800) + (10 * 1450)
    assert summary.value_by_category == {"Kitchen": 21600, "Coffee": 14500}

    report = inv.render_inventory_report(summary)
    assert "¥36,100" in report
    assert "Line 3:" in report


def test_summarize_empty_csv_with_header_only(tmp_path: Path) -> None:
    csv_file = tmp_path / "empty.csv"
    csv_file.write_text(
        "sku,name,category,quantity,unit_price_yen\n", encoding="utf-8"
    )
    summary = inv.summarize_inventory(csv_file)
    assert summary.valid_rows == 0
    assert summary.total_value_yen == 0
    assert summary.issues == []


def test_examples_and_milestones(tmp_path: Path) -> None:
    floors = ex_iter.FloorRange(1, 3)
    assert list(floors) == [1, 2, 3]
    assert list(floors) == [1, 2, 3]
    cd = ex_iter.CountdownIterator(2)
    assert list(cd) == [2, 1]
    assert list(cd) == []

    assert ex_pipe.eager_positive_squares([-2, 3, 4]) == 25
    assert ex_pipe.lazy_positive_squares([-2, 3, 4]) == 25

    conn = ex_cm.ManagedConnection("db")
    with pytest.raises(ValueError), conn:
        raise ValueError("fail")
    assert conn.is_open is False
    assert "CLOSE db (ERROR)" in conn.events

    log_ref = None
    with pytest.raises(RuntimeError), ex_deco.open_audit_session("s") as log:
        log_ref = log
        raise RuntimeError("crash")
    assert log_ref is not None and log_ref.closed is True

    sample = tmp_path / "lines.txt"
    sample.write_text("a\n\nb\n", encoding="utf-8")
    assert ex_deco.count_non_empty_lines(sample) == 2

    # Milestones sanity check
    csv_p = tmp_path / "m.csv"
    csv_p.write_text(
        "sku,name,category,quantity,unit_price_yen\nS1,Mug,Kitchen,2,1000\n",
        encoding="utf-8",
    )
    with m1.ManagedCsvReader(csv_p) as rows:
        assert len(list(rows)) == 1
    assert len(list(m2.stream_valid_items([]))) == 0
    assert m3.summarize_inventory(csv_p).total_value_yen == 2000


def test_debugging_lab_exhaustion_and_leak() -> None:
    assert ex_bug.trigger_exhausted_generator_bug() == (60, 0)
    with pytest.raises(StopIteration):
        ex_bug.trigger_exhausted_next_bug()
    leaked_lock = ex_bug.trigger_leaked_resource_bug()
    assert leaked_lock.locked is True
