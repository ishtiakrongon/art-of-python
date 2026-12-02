"""Guided Project — Complete Reference: Shopping Cart Snapshot & Diff Tool.

Demonstrates Python's sticky-note reference model, safe `None` defaults,
shallow vs. deep snapshot isolation for nested mutable `CartItem` objects,
and a clean diff report comparing two cart snapshots.
"""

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
        # Safe None default + copy of incoming container to avoid aliasing.
        self.items: list[CartItem] = [] if items is None else list(items)

    def _find_item(self, sku: str) -> CartItem | None:
        target = sku.strip().upper()
        for item in self.items:
            if item.sku == target:
                return item
        return None

    def add_item(self, item: CartItem) -> None:
        existing = self._find_item(item.sku)
        if existing is not None:
            existing.quantity += item.quantity
            return
        self.items.append(item)

    def remove_item(self, sku: str) -> None:
        existing = self._find_item(sku)
        if existing is None:
            raise KeyError(f"SKU {sku.strip().upper()} not found in cart.")
        self.items.remove(existing)

    def update_price(self, sku: str, new_price: int) -> None:
        if new_price < 0:
            raise ValueError("new_price must be non-negative.")
        existing = self._find_item(sku)
        if existing is None:
            raise KeyError(f"SKU {sku.strip().upper()} not found in cart.")
        existing.unit_price = new_price

    def update_quantity(self, sku: str, new_quantity: int) -> None:
        if new_quantity <= 0:
            raise ValueError("new_quantity must be positive.")
        existing = self._find_item(sku)
        if existing is None:
            raise KeyError(f"SKU {sku.strip().upper()} not found in cart.")
        existing.quantity = new_quantity

    def total_yen(self) -> int:
        return sum(item.line_total() for item in self.items)

    def shallow_snapshot(self) -> ShoppingCart:
        """Copies outer list only — nested CartItem objects are shared."""
        return ShoppingCart(self.owner, list(self.items))

    def deep_snapshot(self) -> ShoppingCart:
        """Full recursive copy — completely isolated from future mutations."""
        return copy.deepcopy(self)


def diff_carts(before: ShoppingCart, after: ShoppingCart) -> list[str]:
    """Compare two cart snapshots and return human-readable diff lines."""
    before_map = {item.sku: item for item in before.items}
    after_map = {item.sku: item for item in after.items}
    changes: list[str] = []

    for sku, item in before_map.items():
        if sku not in after_map:
            changes.append(f"- REMOVED {sku} ({item.name})")
        else:
            updated = after_map[sku]
            if item.unit_price != updated.unit_price:
                changes.append(
                    f"~ PRICE   {sku}: ¥{item.unit_price:,} "
                    f"-> ¥{updated.unit_price:,}"
                )
            if item.quantity != updated.quantity:
                changes.append(
                    f"~ QTY     {sku}: {item.quantity} -> {updated.quantity}"
                )

    for sku, item in after_map.items():
        if sku not in before_map:
            changes.append(
                f"+ ADDED   {sku} ({item.name}) "
                f"x{item.quantity} @ ¥{item.unit_price:,}"
            )
    return changes


def render_diff_report(before: ShoppingCart, after: ShoppingCart) -> str:
    changes = diff_carts(before, after)
    delta = after.total_yen() - before.total_yen()
    sign = "+" if delta >= 0 else "-"
    divider = "-" * 54
    lines = [
        f"CART DIFF REPORT: {after.owner}",
        divider,
    ]
    if changes:
        lines.extend(changes)
    else:
        lines.append("(no changes)")
    lines.append(divider)
    lines.append(
        f"BEFORE: ¥{before.total_yen():,} | AFTER: ¥{after.total_yen():,} "
        f"| DELTA: {sign}¥{abs(delta):,}"
    )
    return "\n".join(lines)


def main() -> None:
    cart = ShoppingCart("Hana Sato")
    cart.add_item(CartItem("TEA-01", "Uji Matcha", 1_200, 2))
    cart.add_item(CartItem("CUP-02", "Ceramic Teacup", 1_800, 1))

    before_deep = cart.deep_snapshot()
    before_shallow = cart.shallow_snapshot()

    # Mutate live cart after snapshots:
    cart.update_price("TEA-01", 1_500)
    cart.remove_item("CUP-02")
    cart.add_item(CartItem("SWT-03", "Yuzu Mochi", 650, 3))

    print("Deep snapshot isolated?   ", before_deep.total_yen() == 4_200)
    print("Shallow snapshot leaked?  ", before_shallow.total_yen() != 4_200)
    print()
    print(render_diff_report(before_deep, cart))


if __name__ == "__main__":
    main()
