"""Verified reference solutions for Fundamentals 101 — Module 1."""

from __future__ import annotations


# region: ex3-fixed-invoice
def format_invoice(
    guest: str,
    nights: int,
    nightly_yen: int,
    tax_percent: int,
) -> str:
    """Return a single-line formatted hotel invoice in whole yen."""
    clean_name = guest.strip()
    subtotal = nights * nightly_yen
    tax = (subtotal * tax_percent) // 100
    total = subtotal + tax
    return f"{clean_name} ({nights} nights): ¥{total:,}"


# endregion: ex3-fixed-invoice


# region: ex4-format-duration
def format_duration(total_seconds: int) -> str:
    """Convert non-negative seconds into a zero-padded HH:MM:SS string."""
    if total_seconds < 0:
        raise ValueError("total_seconds must be non-negative.")

    hours, rem = divmod(total_seconds, 3600)
    minutes, seconds = divmod(rem, 60)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"


# endregion: ex4-format-duration


# region: ex6-split-bill
def split_bill_yen(
    subtotal_yen: int,
    tax_percent: int,
    diners: int,
) -> str:
    """Split a taxed whole-yen bill evenly and report any remainder yen."""
    if subtotal_yen < 0:
        raise ValueError("subtotal_yen must be non-negative.")
    if tax_percent < 0:
        raise ValueError("tax_percent must be non-negative.")
    if diners <= 0:
        raise ValueError("diners must be positive.")

    tax_yen = (subtotal_yen * tax_percent) // 100
    total_yen = subtotal_yen + tax_yen
    per_diner, remainder = divmod(total_yen, diners)

    lines = [
        f"Subtotal : ¥{subtotal_yen:>8,}",
        f"Tax ({tax_percent:>2}%): ¥{tax_yen:>8,}",
        f"Total    : ¥{total_yen:>8,}",
        f"Per diner: ¥{per_diner:>8,} (x{diners})",
        f"Remainder: ¥{remainder:>8,}",
    ]
    return "\n".join(lines)


# endregion: ex6-split-bill
