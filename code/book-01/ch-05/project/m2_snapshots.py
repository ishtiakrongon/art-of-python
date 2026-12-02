"""Guided Project — Milestone 2: Shallow vs. deep cart snapshots."""

from __future__ import annotations

import copy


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
        self.items: list[CartItem] = [] if items is None else list(items)

    def add_item(self, item: CartItem) -> None:
        self.items.append(item)

    def update_price(self, sku: str, new_price: int) -> None:
        if new_price < 0:
            raise ValueError("new_price must be non-negative.")
        target = sku.strip().upper()
        for item in self.items:
            if item.sku == target:
                item.unit_price = new_price
                return
        raise KeyError(f"SKU {target} not found in cart.")

    def total_yen(self) -> int:
        return sum(item.line_total() for item in self.items)

    def shallow_snapshot(self) -> ShoppingCart:
        """Copies outer list, but SHARES nested CartItem objects!"""
        return ShoppingCart(self.owner, list(self.items))

    def deep_snapshot(self) -> ShoppingCart:
        """Recursively clones every nested CartItem for true isolation."""
        return copy.deepcopy(self)


def main() -> None:
    cart = ShoppingCart("Hana Sato")
    cart.add_item(CartItem("TEA-01", "Uji Matcha", 1_200, 2))

    shallow = cart.shallow_snapshot()
    deep = cart.deep_snapshot()

    # Price hike after snapshots are taken:
    cart.update_price("TEA-01", 1_500)
    print(f"Live cart total:       ¥{cart.total_yen():,}")
    print(f"Shallow snapshot:      ¥{shallow.total_yen():,} (corrupted!)")
    print(f"Deep snapshot:         ¥{deep.total_yen():,} (isolated!)")


if __name__ == "__main__":
    main()
