"""Guided Project — Milestone 2: Lazy Generator Filtering Malformed Rows."""

from collections.abc import Iterable, Iterator
from dataclasses import dataclass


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


def stream_valid_items(
    rows: Iterable[dict[str, str]],
    issues: list[RowIssue] | None = None,
) -> Iterator[InventoryItem]:
    """Lazily validate CSV rows, recording bad rows without crashing."""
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


def main() -> None:
    raw_rows = [
        {
            "sku": "sku-101",
            "name": "Mug",
            "category": "Kitchen",
            "quantity": "10",
            "unit_price_yen": "1800",
        },
        {
            "sku": "sku-bad",
            "name": "Broken",
            "category": "Kitchen",
            "quantity": "abc",
            "unit_price_yen": "900",
        },
    ]
    issues: list[RowIssue] = []
    valid = list(stream_valid_items(raw_rows, issues=issues))
    print("Valid items:", len(valid), "| Issues:", len(issues))


if __name__ == "__main__":
    main()
