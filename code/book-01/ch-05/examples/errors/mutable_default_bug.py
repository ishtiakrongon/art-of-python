"""Debugging Lab: The infamous mutable default argument trap."""


class BrokenCart:
    # BUG: `items: list[str] = []` is evaluated ONCE when `def __init__`
    # runs at class definition time — NOT on every BrokenCart() call!
    def __init__(self, owner: str, items: list[str] = []) -> None:
        self.owner = owner
        self.items = items

    def add(self, sku: str) -> None:
        self.items.append(sku)


def trigger_bug() -> None:
    hana = BrokenCart("Hana Sato")
    kenji = BrokenCart("Kenji Mori")

    hana.add("MATCHA-01")
    hana.add("MOCHI-02")

    # Kenji never added anything, yet both carts share the EXACT same list!
    assert kenji.items == [], (
        f"Mutable default leaked Hana's items into Kenji: {kenji.items} "
        f"(same list? {hana.items is kenji.items})"
    )


if __name__ == "__main__":
    trigger_bug()
