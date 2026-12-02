"""Returning NotImplemented enables Python's reflected operator fallback."""

from decimal import Decimal


class ScaledRate:
    def __init__(self, per_hour: str) -> None:
        self.per_hour = Decimal(per_hour)

    def __mul__(self, other: object) -> ScaledRate:
        if isinstance(other, int) and not isinstance(other, bool):
            return ScaledRate(str(self.per_hour * other))
        return NotImplemented

    def __rmul__(self, other: object) -> ScaledRate:
        # Invoked when left operand (e.g. int) returns NotImplemented
        return self.__mul__(other)

    def __repr__(self) -> str:
        return f"ScaledRate('{self.per_hour}')"


if __name__ == "__main__":
    rate = ScaledRate("45.00")
    print("rate * 3 =", rate * 3)
    print(
        "3 * rate =", 3 * rate
    )  # int.__mul__ returns NotImplemented -> __rmul__
