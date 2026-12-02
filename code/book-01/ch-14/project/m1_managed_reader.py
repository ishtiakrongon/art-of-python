"""Guided Project — Milestone 1: ManagedCsvReader Context Manager."""

import csv
import tempfile
from collections.abc import Iterator
from io import TextIOWrapper
from pathlib import Path
from types import TracebackType


class ManagedCsvReader:
    """Context manager opening a UTF-8 CSV file with deterministic close."""

    def __init__(self, path: Path) -> None:
        self._path = path
        self._file: TextIOWrapper | None = None
        self._reader: csv.DictReader[str] | None = None
        self.closed = False

    def __enter__(self) -> ManagedCsvReader:
        self._file = self._path.open("r", encoding="utf-8", newline="")
        self._reader = csv.DictReader(self._file)
        self.closed = False
        return self

    def __iter__(self) -> Iterator[dict[str, str]]:
        if self._reader is None or self.closed:
            raise RuntimeError("ManagedCsvReader must be used inside `with`.")
        return iter(self._reader)

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> bool:
        if self._file is not None:
            self._file.close()
        self.closed = True
        return False


def main() -> None:
    sample = "sku,name,qty\nSKU-1,Mug,4\nSKU-2,Kettle,2\n"
    with tempfile.TemporaryDirectory() as tmp:
        csv_path = Path(tmp) / "sample.csv"
        csv_path.write_text(sample, encoding="utf-8")
        reader = ManagedCsvReader(csv_path)
        with reader as rows:
            for row in rows:
                print(row["sku"], "->", row["name"], "x", row["qty"])
        print("Reader closed?", reader.closed)


if __name__ == "__main__":
    main()
