"""Module 7 examples: pure functions tested with pytest (AAA, raises, tmp)."""

from __future__ import annotations

from pathlib import Path


# region: discount_under_test
def compute_ticket_price(base_yen: int, age: int) -> int:
    """Return whole-yen museum ticket price with age-based discounts."""
    if base_yen <= 0:
        raise ValueError("base_yen must be positive.")
    if age < 0 or age > 130:
        raise ValueError("age must be between 0 and 130.")
    if age < 6:
        return 0
    if age < 18 or age >= 65:
        return base_yen // 2
    return base_yen


# endregion: discount_under_test


# region: notes_under_test
def save_shift_note(path: Path, author: str, message: str) -> None:
    """Write a single UTF-8 shift note after validating inputs."""
    if not author.strip():
        raise ValueError("author must not be empty.")
    if not message.strip():
        raise ValueError("message must not be empty.")
    line = f"[{author.strip()}] {message.strip()}\n"
    path.write_text(line, encoding="utf-8")


# endregion: notes_under_test
