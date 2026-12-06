"""Verified reference solutions for Fundamentals 101 — Module 7."""

from __future__ import annotations

from pathlib import Path


# region: ex4_classify_score
def classify_score(score: int) -> str:
    """Map an integer exam score (0..100) to a letter grade A..F."""
    if isinstance(score, bool) or not isinstance(score, int):
        raise ValueError("score must be an integer, not bool.")
    if score < 0 or score > 100:
        raise ValueError("score must be between 0 and 100.")
    if score >= 90:
        return "A"
    if score >= 80:
        return "B"
    if score >= 70:
        return "C"
    if score >= 60:
        return "D"
    return "F"


# endregion: ex4_classify_score


# region: ex5_weighted_average
def average_unit_price(orders: list[dict[str, int]]) -> int:
    """Return weighted integer average unit price (total_yen // total_qty)."""
    if not orders:
        raise ValueError("orders must not be empty.")

    total_yen = 0
    total_qty = 0
    for order in orders:
        qty = order["qty"]
        unit_yen = order["unit_yen"]
        if qty < 0 or unit_yen < 0:
            raise ValueError("qty and unit_yen must be non-negative.")
        total_yen += qty * unit_yen
        total_qty += qty

    if total_qty == 0:
        raise ValueError("total quantity must be positive.")
    return total_yen // total_qty


# endregion: ex5_weighted_average


# region: ex6_bookmarks
def save_bookmarks(path: Path, urls: list[str]) -> int:
    """Validate, deduplicate (preserving order), and save HTTPS URLs."""
    if not urls:
        raise ValueError("urls must not be empty.")

    seen: set[str] = set()
    cleaned: list[str] = []
    for raw in urls:
        url = raw.strip()
        if not url.startswith("https://") or len(url) <= len("https://"):
            raise ValueError(f"Invalid HTTPS URL: {raw!r}")
        if url not in seen:
            seen.add(url)
            cleaned.append(url)

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(cleaned) + "\n", encoding="utf-8")
    return len(cleaned)


def load_bookmarks(path: Path) -> list[str]:
    """Load saved bookmark URLs line-by-line from UTF-8 text."""
    lines = path.read_text(encoding="utf-8").splitlines()
    return [line.strip() for line in lines if line.strip()]


# endregion: ex6_bookmarks
