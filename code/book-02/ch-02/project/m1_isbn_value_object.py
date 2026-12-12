"""Milestone 1: Self-validating Value Objects (Isbn and CallNumber)."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Isbn:
    digits: str

    def __post_init__(self) -> None:
        cleaned = self.digits.replace("-", "").replace(" ", "")
        if len(cleaned) != 13 or not cleaned.isdigit():
            raise ValueError(f"ISBN-13 must have 13 digits: {self.digits!r}")
        checksum = sum(
            int(ch) * (1 if idx % 2 == 0 else 3)
            for idx, ch in enumerate(cleaned)
        )
        if checksum % 10 != 0:
            raise ValueError(f"Invalid ISBN-13 checksum: {self.digits!r}")
        object.__setattr__(self, "digits", cleaned)

    def formatted(self) -> str:
        d = self.digits
        return f"{d[:3]}-{d[3]}-{d[4:7]}-{d[7:12]}-{d[12]}"


@dataclass(frozen=True, slots=True)
class CallNumber:
    section: str
    shelf_code: str

    def __post_init__(self) -> None:
        sec = self.section.strip().upper()
        code = self.shelf_code.strip().upper()
        if not sec or not code:
            raise ValueError("CallNumber section and shelf_code required.")
        object.__setattr__(self, "section", sec)
        object.__setattr__(self, "shelf_code", code)

    def label(self) -> str:
        return f"{self.section}-{self.shelf_code}"


def main() -> None:
    isbn = Isbn("978-4-000-00101-4")
    call_no = CallNumber("cs", "402b")
    print(f"ISBN: {isbn.formatted()} | Shelf: {call_no.label()}")


if __name__ == "__main__":
    main()
