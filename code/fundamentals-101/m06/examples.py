"""Module 6 examples: pathlib, text streaming, JSON, exceptions, assert."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


# region: pathlib_basics
def build_report_path(base_dir: Path, year: int, name: str) -> Path:
    """Compose a cross-platform path and ensure its parent folder exists."""
    report_path = base_dir / "reports" / str(year) / f"{name}.txt"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    return report_path


def write_and_read_note(note_path: Path, text: str) -> str:
    """Write and read UTF-8 text cleanly with pathlib convenience methods."""
    note_path.write_text(text, encoding="utf-8")
    return note_path.read_text(encoding="utf-8")


# endregion: pathlib_basics


# region: streaming_lines
def count_matching_lines(file_path: Path, keyword: str) -> int:
    """Stream a file line-by-line with a context manager (low memory)."""
    matches = 0
    with file_path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if keyword in line:
                matches += 1
    return matches


# endregion: streaming_lines


# region: json_roundtrip
def save_menu_json(path: Path, menu: dict[str, int]) -> None:
    """Serialize a dict to pretty UTF-8 JSON (preserving ¥ and kanji)."""
    with path.open("w", encoding="utf-8") as handle:
        json.dump(menu, handle, indent=2, ensure_ascii=False)


def load_menu_json(path: Path) -> dict[str, Any]:
    """Load JSON back from disk with explicit UTF-8 decoding."""
    with path.open("r", encoding="utf-8") as handle:
        data: dict[str, Any] = json.load(handle)
    return data


# endregion: json_roundtrip


# region: exception_clauses
def read_integer_setting(path: Path, default: int = 0) -> int:
    """Demonstrate try / except / else / finally with specific errors."""
    status = "started"
    raw = ""
    try:
        raw = path.read_text(encoding="utf-8").strip()
        value = int(raw)
    except FileNotFoundError:
        status = "missing"
        return default
    except ValueError as exc:
        status = "invalid"
        raise ValueError(f"Expected integer in {path.name}: {raw!r}") from exc
    else:
        status = "loaded"
        return value
    finally:
        # Always runs, even when returning or raising above
        assert status in {"missing", "invalid", "loaded"}


# endregion: exception_clauses


# region: valueerror_vs_assert
def apply_discount(price_yen: int, percent: int) -> int:
    """Validate caller input with ValueError; guard invariants with assert."""
    if price_yen < 0:
        raise ValueError("price_yen must be non-negative.")
    if not 0 <= percent <= 100:
        raise ValueError("percent must be between 0 and 100.")

    discounted = price_yen - (price_yen * percent) // 100
    # Internal post-condition invariant (never for untrusted input)
    assert 0 <= discounted <= price_yen
    return discounted


# endregion: valueerror_vs_assert
