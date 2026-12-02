"""Using @contextlib.contextmanager with try/finally and pathlib.Path."""

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path


class AuditLog:
    def __init__(self) -> None:
        self.closed = False
        self.entries: list[str] = []


@contextmanager
def open_audit_session(label: str) -> Iterator[AuditLog]:
    """Always wrap `yield` in try/finally so crashes never leak cleanup."""
    log = AuditLog()
    log.entries.append(f"START:{label}")
    try:
        yield log
    finally:
        log.entries.append(f"END:{label}")
        log.closed = True


def count_non_empty_lines(file_path: Path) -> int:
    """Count non-empty lines lazily using pathlib.Path + `with`."""
    with file_path.open("r", encoding="utf-8") as handle:
        return sum(1 for line in handle if line.strip())


if __name__ == "__main__":
    with open_audit_session("nightly-sync") as session:
        session.entries.append("PROCESSED:42")
    print("Entries:", session.entries, "| closed?", session.closed)
