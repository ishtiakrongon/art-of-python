"""Shallow copy vs. deep copy with nested mutable CartItem objects."""

import copy


class CartItem:
    def __init__(self, sku: str, unit_price: int, qty: int = 1) -> None:
        self.sku = sku
        self.unit_price = unit_price
        self.qty = qty

    def __repr__(self) -> str:
        return f"CartItem({self.sku!r}, ¥{self.unit_price}, qty={self.qty})"


def main() -> None:
    original = [CartItem("TEA-01", 1200, 2)]

    shallow = copy.copy(original)  # New outer list, SAME CartItem inside!
    deep = copy.deepcopy(original)  # New outer list AND cloned CartItem!

    print("Outer list distinct (shallow)?", shallow is not original)
    print("Nested item shared (shallow)? ", shallow[0] is original[0])
    print("Nested item shared (deep)?    ", deep[0] is original[0])

    # Mutate the nested item's price in `original`:
    original[0].unit_price = 1500
    print("Original:", original[0])
    print("Shallow: ", shallow[0], "<- LEAKED!")
    print("Deep:    ", deep[0], "<- ISOLATED!")


if __name__ == "__main__":
    main()
