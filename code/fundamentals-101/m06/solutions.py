"""Verified reference solutions for Fundamentals 101 — Module 6."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


# region: ex3_fixed_config
def save_room_rates(path: Path, rates: dict[str, int]) -> None:
    """Persist string-keyed room rates to UTF-8 JSON using a with-block."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(rates, handle, indent=2, ensure_ascii=False)


def load_room_rates(path: Path) -> dict[str, int]:
    """Load string-keyed room rates back from UTF-8 JSON."""
    with path.open("r", encoding="utf-8") as handle:
        raw: dict[str, int] = json.load(handle)
    return raw


# endregion: ex3_fixed_config


# region: ex4_log_counter
def count_log_levels(log_path: Path) -> dict[str, int]:
    """Stream a log file and count normalized LEVEL prefixes."""
    counts: dict[str, int] = {}
    with log_path.open("r", encoding="utf-8") as handle:
        for line_no, raw_line in enumerate(handle, start=1):
            stripped = raw_line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            if ":" not in stripped:
                raise ValueError(
                    f"Line {line_no}: missing ':' separator in {stripped!r}"
                )
            level, _message = stripped.split(":", maxsplit=1)
            normalized = level.strip().upper()
            if not normalized:
                raise ValueError(f"Line {line_no}: empty log level.")
            counts[normalized] = counts.get(normalized, 0) + 1
    return counts


# endregion: ex4_log_counter


# region: ex5_cafeteria_menu
def load_cafeteria_menu(path: Path) -> dict[str, int]:
    """Load and validate a dish -> positive yen price JSON mapping."""
    if not path.exists():
        return {}

    try:
        raw_text = path.read_text(encoding="utf-8")
        parsed: Any = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON in {path.name}") from exc

    if not isinstance(parsed, dict):
        raise ValueError("Menu JSON root must be an object.")

    menu: dict[str, int] = {}
    for key, value in parsed.items():
        if not isinstance(key, str) or not key.strip():
            raise ValueError("Dish names must be non-empty strings.")
        if (
            isinstance(value, bool)
            or not isinstance(value, int)
            or value <= 0
        ):
            raise ValueError(
                f"Price for {key!r} must be a positive whole-yen int."
            )
        menu[key] = value
    return menu


# endregion: ex5_cafeteria_menu


# region: ex6_atomic_ledger
def append_expense(
    ledger_path: Path,
    item: str,
    yen: int,
) -> list[dict[str, str | int]]:
    """Validate, append to a JSON ledger, and replace the file atomically."""
    clean_item = item.strip()
    if not clean_item:
        raise ValueError("item must not be empty.")
    if isinstance(yen, bool) or yen <= 0:
        raise ValueError("yen must be a positive integer.")

    entries: list[dict[str, str | int]] = []
    if ledger_path.exists():
        try:
            loaded: Any = json.loads(ledger_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ValueError(
                f"Corrupt ledger JSON: {ledger_path.name}"
            ) from (exc)
        if not isinstance(loaded, list):
            raise ValueError("Ledger JSON root must be a list.")
        entries = loaded

    entries.append({"item": clean_item, "yen": yen})

    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = ledger_path.with_suffix(".tmp")
    payload = json.dumps(entries, indent=2, ensure_ascii=False)
    tmp_path.write_text(payload, encoding="utf-8")
    tmp_path.replace(ledger_path)
    return entries


# endregion: ex6_atomic_ledger
