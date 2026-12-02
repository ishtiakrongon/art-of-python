"""Guided Project — Milestone 1: CartItem & ShoppingCart safe defaults."""


class CartItem:
    def __init__(
        self,
        sku: str,
        name: str,
        unit_price: int,
        quantity: int = 1,
    ) -> None:
        if not sku.strip() or not name.strip():
            raise ValueError("sku and name must not be empty.")
        if unit_price < 0:
            raise ValueError("unit_price must be non-negative.")
        if quantity <= 0:
            raise ValueError("quantity must be positive.")

        self.sku = sku.strip().upper()
        self.name = name.strip()
        self.unit_price = unit_price
        self.quantity = quantity

    def line_total(self) -> int:
        return self.unit_price * self.quantity


class ShoppingCart:
    def __init__(
        self,
        owner: str,
        items: list[CartItem] | None = None,
    ) -> None:
        if not owner.strip():
            raise ValueError("owner must not be empty.")
        self.owner = owner.strip()
        # Safe None default + fresh list copy so caller aliasing can't leak!
        self.items: list[CartItem] = [] if items is None else list(items)

    def add_item(self, item: CartItem) -> None:
        self.items.append(item)

    def total_yen(self) -> int:
        return sum(item.line_total() for item in self.items)


def main() -> None:
    hana = ShoppingCart("Hana Sato")
    kenji = ShoppingCart("Kenji Mori")
    hana.add_item(CartItem("TEA-01", "Uji Matcha", 1_200, 2))

    print(f"Hana total:  ¥{hana.total_yen():,} ({len(hana.items)} item)")
    print(f"Kenji total: ¥{kenji.total_yen():,} ({len(kenji.items)} items)")


if __name__ == "__main__":
    main()
