"""Value Object example: normalized, checksum-validated ISBN-13."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Isbn:
    digits: str

    def __post_init__(self) -> None:
        cleaned = self.digits.replace("-", "").replace(" ", "")
        if len(cleaned) != 13 or not cleaned.isdigit():
            raise ValueError(f"ISBN-13 must have 13 digits: {self.digits!r}")
        total = sum(
            int(ch) * (1 if idx % 2 == 0 else 3)
            for idx, ch in enumerate(cleaned)
        )
        if total % 10 != 0:
            raise ValueError(f"Invalid ISBN-13 checksum: {self.digits!r}")
        # Frozen dataclass normalization via object.__setattr__
        object.__setattr__(self, "digits", cleaned)

    def formatted(self) -> str:
        d = self.digits
        return f"{d[:3]}-{d[3]}-{d[4:7]}-{d[7:12]}-{d[12]}"


def main() -> None:
    a = Isbn("978-4-000-00101-4")
    b = Isbn("9784000001014")
    print("Equal by value?", a == b)
    print("Same hash?     ", hash(a) == hash(b))
    print("Formatted:     ", b.formatted())


if __name__ == "__main__":
    main()
