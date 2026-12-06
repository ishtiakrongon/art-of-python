"""Intentional runtime-error script to demonstrate Python 3.14 tracebacks."""

from __future__ import annotations


def line_item_total(item: dict[str, int]) -> int:
    return item["unit_price"] * item["qty"]


def receipt_subtotal(items: list[dict[str, int]]) -> int:
    return sum(line_item_total(entry) for entry in items)


def run_demo() -> int:
    order = [
        {"unit_price": 480, "qty": 2},
        {
            "unit_price": 320,
            "quantity": 1,
        },  # Typo: 'quantity' instead of 'qty'
    ]
    return receipt_subtotal(order)


if __name__ == "__main__":
    print(run_demo())
