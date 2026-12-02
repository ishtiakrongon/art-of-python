"""Debugging Lab (Intentional Bugs): bad NotImplementedError & missing __hash__."""


class BrokenMoneyAdd:
    """BUG: raises NotImplementedError instead of returning NotImplemented."""

    def __init__(self, cents: int) -> None:
        self.cents = cents

    def __add__(self, other: object) -> "BrokenMoneyAdd":
        if not isinstance(other, BrokenMoneyAdd):
            raise NotImplementedError("Cannot add this type!")
        return BrokenMoneyAdd(self.cents + other.cents)


class RightAdder:
    """Right-hand type that WOULD have handled BrokenMoneyAdd via __radd__."""

    def __radd__(self, left: BrokenMoneyAdd) -> int:
        return left.cents + 100


class UnhashableTag:
    """BUG: defines __eq__ without __hash__, so Python sets __hash__ = None."""

    def __init__(self, label: str) -> None:
        self.label = label

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, UnhashableTag):
            return NotImplemented
        return self.label == other.label


def trigger_not_implemented_error_bug() -> int:
    # Raising NotImplementedError aborts immediately; RightAdder.__radd__ never runs!
    return BrokenMoneyAdd(50) + RightAdder()


def trigger_unhashable_bug() -> set[UnhashableTag]:
    return {UnhashableTag("vip")}
