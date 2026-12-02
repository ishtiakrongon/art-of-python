"""Guided Project — Milestone 3: Single-Pass O(1)-Row Streaming Summary."""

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


def main() -> None:
    csv_text = (
        "sku,name,category,quantity,unit_price_yen\n"
        "sku-101,Ceramic Mug,Kitchen,12,1800\n"
        "sku-204,House Roast,Coffee,20,1450\n"
    )
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "inv.csv"
        path.write_text(csv_text, encoding="utf-8")
        s = summarize_inventory(path)
        print(f"Valid: {s.valid_rows} | Total: ¥{s.total_value_yen:,}")


if __name__ == "__main__":
    main()
