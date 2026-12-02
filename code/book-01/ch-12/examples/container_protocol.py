"""Integrating a custom class with len(), indexing, slicing, and `in`."""

from typing import overload


class ReceiptLedger:
    def __init__(self, entries: list[str] | None = None) -> None:
        self._entries: list[str] = list(entries) if entries else []

    def record(self, entry: str) -> None:
        self._entries.append(entry)

    def __len__(self) -> int:
        return len(self._entries)

    @overload
    def __getitem__(self, index: int) -> str: ...

    @overload
    def __getitem__(self, index: slice) -> list[str]: ...

    def __getitem__(self, index: int | slice) -> str | list[str]:
        return self._entries[index]

    def __contains__(self, item: object) -> bool:
        return item in self._entries

    def __repr__(self) -> str:
        return f"ReceiptLedger({self._entries!r})"


if __name__ == "__main__":
    ledger = ReceiptLedger(["INV-001", "INV-002", "INV-003"])
    print("Length:", len(ledger))
    print("First:", ledger[0])
    print("Last two:", ledger[-2:])
    print("Has INV-002?", "INV-002" in ledger)
    print("Truthy?", bool(ledger))
