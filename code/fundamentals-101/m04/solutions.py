"""Verified reference solutions for Fundamentals 101 — Module 4."""

from __future__ import annotations


# region: ex3-fixed-prune
def prune_and_label(
    stock: dict[str, int],
    notes: dict[str, str],
    min_qty: int,
) -> dict[str, str]:
    """Return labeled strings for items meeting min_qty without mutation."""
    kept = {sku: qty for sku, qty in stock.items() if qty >= min_qty}
    return {
        sku: f"{qty} ({notes.get(sku, 'standard')})"
        for sku, qty in kept.items()
    }


# endregion: ex3-fixed-prune


# region: ex4-word-frequencies
def word_frequencies(text: str) -> dict[str, int]:
    """Count lowercase words after stripping edge punctuation."""
    punctuation = ".,!?;:\"'()"
    counts: dict[str, int] = {}
    for raw_token in text.split():
        word = raw_token.strip(punctuation).lower()
        if not word:
            continue
        counts[word] = counts.get(word, 0) + 1
    return counts


# endregion: ex4-word-frequencies


# region: ex5-group-by-dept
def group_by_department(
    records: list[dict[str, str]],
) -> dict[str, list[str]]:
    """Map each department to a sorted list of staff names."""
    grouped: dict[str, list[str]] = {}
    for record in records:
        dept = record["department"]
        grouped.setdefault(dept, []).append(record["name"])

    return {dept: sorted(names) for dept, names in grouped.items()}


# endregion: ex5-group-by-dept


# region: ex6-inventory-diff
def diff_inventories(
    current: dict[str, int],
    target: dict[str, int],
) -> tuple[dict[str, int], dict[str, int], list[str]]:
    """Compare current stock against target levels using set algebra.

    Returns (to_order, surplus, discontinued):
    - to_order: SKUs where target > current (including brand-new SKUs).
    - surplus: shared SKUs where current > target.
    - discontinued: sorted SKUs present in current but absent in target.
    """
    shared_skus = current.keys() & target.keys()
    discontinued = sorted(current.keys() - target.keys())

    to_order = {
        sku: desired - current.get(sku, 0)
        for sku, desired in target.items()
        if desired > current.get(sku, 0)
    }
    surplus = {
        sku: current[sku] - target[sku]
        for sku in shared_skus
        if current[sku] > target[sku]
    }
    return to_order, surplus, discontinued


# endregion: ex6-inventory-diff
