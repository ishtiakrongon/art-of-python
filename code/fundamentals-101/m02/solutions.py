"""Verified reference solutions for Fundamentals 101 — Module 2."""

from __future__ import annotations


# region: ex3-fixed-retry
def count_valid_retries(attempts: list[int], max_allowed: int) -> int:
    """Count non-zero attempts up to and including max_allowed."""
    idx = 0
    counted = 0
    while idx < len(attempts):
        value = attempts[idx]
        idx += 1  # Advance before any continue branch
        if value <= 0:
            continue
        if value <= max_allowed:
            counted += 1
    return counted


def classify_latency_ms(ms: int) -> str:
    """Order thresholds from narrowest/fastest to broadest."""
    if ms < 50:
        return "fast"
    if ms < 200:
        return "normal"
    return "slow"


# endregion: ex3-fixed-retry


# region: ex4-match-command
def _parse_int(token: str) -> int | None:
    """Parse a base-10 integer string (with optional leading +/-)."""
    stripped = token.strip()
    if not stripped:
        return None
    body = stripped[1:] if stripped[0] in {"+", "-"} else stripped
    return int(stripped) if body.isdigit() else None


def evaluate_command(tokens: list[str]) -> str:
    """Evaluate a tokenized CLI command using structural match/case."""
    match tokens:
        case ["ping"]:
            return "PONG"
        case ["echo", *words]:
            return " ".join(words) if words else "EMPTY"
        case ["add", raw_a, raw_b]:
            a = _parse_int(raw_a)
            b = _parse_int(raw_b)
            if a is not None and b is not None:
                return str(a + b)
            return "INVALID_ARGS"
        case ["quit"] | ["exit"]:
            return "BYE"
        case _:
            return "UNKNOWN"


# endregion: ex4-match-command


# region: ex5-rle
def run_length_encode(text: str) -> list[tuple[str, int]]:
    """Compress consecutive identical characters into (char, count) pairs."""
    if not text:
        return []

    encoded: list[tuple[str, int]] = []
    current_char = text[0]
    run_length = 1

    for ch in text[1:]:
        if ch == current_char:
            run_length += 1
        else:
            encoded.append((current_char, run_length))
            current_char = ch
            run_length = 1

    encoded.append((current_char, run_length))
    return encoded


# endregion: ex5-rle


# region: ex6-collatz
def collatz_steps(n: int, max_steps: int = 1000) -> int | None:
    """Count steps to reach 1 via the Collatz map, bounded by max_steps."""
    if n <= 0:
        raise ValueError("n must be a positive integer.")
    if max_steps < 0:
        raise ValueError("max_steps must be non-negative.")

    steps = 0
    current = n
    while current != 1:
        if steps >= max_steps:
            return None
        current = current // 2 if current % 2 == 0 else 3 * current + 1
        steps += 1
    return steps


# endregion: ex6-collatz
