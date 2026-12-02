"""Guided Project — Complete Reference: Streaming Inventory CSV Processor.

Combines:
- Custom context manager (`ManagedCsvReader`) backed by `pathlib.Path` for
  deterministic file cleanup even on exceptions.
- Lazy generator (`stream_valid_items`) keeping only one parsed row in RAM
  at any time while capturing malformed rows without aborting the stream.
- Single-pass `summarize_inventory` aggregating totals in O(n) time and
  O(c + e) memory (c categories + e errors), never materializing all rows.
"""

import csv
import tempfile
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from io import TextIOWrapper
from pathlib import Path
from types import TracebackType


@dataclass(frozen=True, slots=True)
class InventoryItem:
    sku: str
    name: str
    category: str
    quantity: int
    unit_price_yen: int

    def stock_value_yen(self) -> int:
        return self.quantity * self.unit_price_yen


@dataclass(frozen=True, slots=True)
class RowIssue:
    row_number: int
    reason: str


@dataclass(slots=True)
class InventorySummary:
    valid_rows: int = 0
    total_units: int = 0
    total_value_yen: int = 0
    value_by_category: dict[str, int] = field(default_factory=dict)
    issues: list[RowIssue] = field(default_factory=list)


class ManagedCsvReader:
    """Context manager wrapping a UTF-8 CSV DictReader with safe teardown."""

    def __init__(self, path: Path) -> None:
        self._path = path
        self._file: TextIOWrapper | None = None
        self._reader: csv.DictReader[str] | None = None
        self.closed = False

    def __enter__(self) -> ManagedCsvReader:
        self._file = self._path.open("r", encoding="utf-8", newline="")
        self._reader = csv.DictReader(self._file)
        self.closed = False
        return self

    def __iter__(self) -> Iterator[dict[str, str]]:
        if self._reader is None or self.closed:
            raise RuntimeError("ManagedCsvReader must be used inside `with`.")
        return iter(self._reader)

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> bool:
        if self._file is not None:
            self._file.close()
        self.closed = True
        return False


def stream_valid_items(
    rows: Iterable[dict[str, str]],
    issues: list[RowIssue] | None = None,
) -> Iterator[InventoryItem]:
    """Yield valid InventoryItem records lazily; collect malformed rows."""
    for row_num, raw in enumerate(rows, start=2):
        sku = (raw.get("sku") or "").strip().upper()
        name = (raw.get("name") or "").strip()
        category = (raw.get("category") or "").strip()
        if not sku or not name or not category:
            if issues is not None:
                issues.append(
                    RowIssue(row_num, "Missing required text field")
                )
            continue
        try:
            qty = int((raw.get("quantity") or "").strip())
            price = int((raw.get("unit_price_yen") or "").strip())
        except ValueError:
            if issues is not None:
                issues.append(
                    RowIssue(row_num, "Non-integer quantity or price")
                )
            continue
        if qty < 0 or price < 0:
            if issues is not None:
                issues.append(RowIssue(row_num, "Negative quantity or price"))
            continue
        yield InventoryItem(sku, name, category, qty, price)


def summarize_inventory(csv_path: Path) -> InventorySummary:
    """Stream a CSV file and aggregate inventory totals in one pass."""
    summary = InventorySummary()
    with ManagedCsvReader(csv_path) as rows:
        for item in stream_valid_items(rows, issues=summary.issues):
            value = item.stock_value_yen()
            summary.valid_rows += 1
            summary.total_units += item.quantity
            summary.total_value_yen += value
            summary.value_by_category[item.category] = (
                summary.value_by_category.get(item.category, 0) + value
            )
    return summary


def render_inventory_report(summary: InventorySummary) -> str:
    lines = [
        "STREAMING INVENTORY SUMMARY",
        "-" * 46,
        f"Valid SKUs processed:  {summary.valid_rows}",
        f"Malformed rows skipped:{len(summary.issues):>2}",
        f"Total units in stock:  {summary.total_units}",
        f"Total inventory value: ¥{summary.total_value_yen:,}",
        "-" * 46,
    ]
    for category, subtotal in sorted(summary.value_by_category.items()):
        lines.append(f"  Category {category:<12}: ¥{subtotal:>9,}")
    if summary.issues:
        lines.append("-" * 46)
        lines.append("Skipped Rows:")
        for issue in summary.issues:
            lines.append(f"  Line {issue.row_number}: {issue.reason}")
    return "\n".join(lines)


def main() -> None:
    sample_csv = (
        "sku,name,category,quantity,unit_price_yen\n"
        "sku-101,Ceramic Mug,Kitchen,12,1800\n"
        "sku-105,Pour-Over Kettle,Kitchen,5,6400\n"
        "sku-bad1,Corrupt Qty,Coffee,twelve,1450\n"
        "sku-204,House Roast 250g,Coffee,20,1450\n"
        ",Missing SKU,Coffee,4,900\n"
        "sku-301,Linen Apron,Apparel,8,3200\n"
    )
    with tempfile.TemporaryDirectory() as tmp:
        csv_path = Path(tmp) / "warehouse_inventory.csv"
        csv_path.write_text(sample_csv, encoding="utf-8")
        summary = summarize_inventory(csv_path)
        print(render_inventory_report(summary))


if __name__ == "__main__":
    main()
