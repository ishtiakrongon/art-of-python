"""Guided Project — Complete Reference: Typed Product & Order Catalog.

Demonstrates:
- Frozen, slotted Value Objects (`Price`, `OrderLine`) with `__post_init__`.
- Identity-driven Entities (`Product`, `Order`) using `field(compare=False)`.
- Safe per-instance mutable collections via `field(default_factory=list)`.
- Single-pass O(n) order total and category-grouping functions.
"""

from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class Price:
    """Immutable whole-yen price value object."""

    amount_yen: int
    currency: str = "JPY"

    def __post_init__(self) -> None:
        if self.amount_yen < 0:
            raise ValueError("amount_yen must be non-negative.")
        cleaned = self.currency.strip().upper()
        if len(cleaned) != 3 or not cleaned.isalpha():
            raise ValueError("currency must be a 3-letter ISO code.")
        object.__setattr__(self, "currency", cleaned)

    def scale(self, quantity: int) -> Price:
        if quantity < 0:
            raise ValueError("quantity must be non-negative.")
        return Price(self.amount_yen * quantity, self.currency)

    def format_yen(self) -> str:
        return f"¥{self.amount_yen:,}"


@dataclass(slots=True)
class Product:
    """Catalog entity identified uniquely by its normalized SKU."""

    sku: str
    name: str = field(compare=False)
    category: str = field(compare=False)
    unit_price: Price = field(compare=False)

    def __post_init__(self) -> None:
        if not self.sku.strip():
            raise ValueError("sku must not be empty.")
        if not self.name.strip():
            raise ValueError("name must not be empty.")
        if not self.category.strip():
            raise ValueError("category must not be empty.")
        self.sku = self.sku.strip().upper()
        self.name = self.name.strip()
        self.category = self.category.strip()


@dataclass(frozen=True, slots=True)
class OrderLine:
    """Immutable line item capturing a product and positive quantity."""

    product: Product
    quantity: int

    def __post_init__(self) -> None:
        if self.quantity <= 0:
            raise ValueError("quantity must be positive.")

    def line_total(self) -> Price:
        return self.product.unit_price.scale(self.quantity)


@dataclass(slots=True)
class Order:
    """Order entity aggregating immutable line items."""

    order_id: str
    customer_name: str = field(compare=False)
    lines: list[OrderLine] = field(default_factory=list, compare=False)

    def __post_init__(self) -> None:
        if not self.order_id.strip():
            raise ValueError("order_id must not be empty.")
        if not self.customer_name.strip():
            raise ValueError("customer_name must not be empty.")
        self.order_id = self.order_id.strip().upper()
        self.customer_name = self.customer_name.strip()

    def add_item(self, product: Product, quantity: int) -> None:
        self.lines.append(OrderLine(product, quantity))

    def total_yen(self) -> int:
        return sum(line.line_total().amount_yen for line in self.lines)

    def item_count(self) -> int:
        return sum(line.quantity for line in self.lines)


def totals_by_category(order: Order) -> dict[str, int]:
    """Group order subtotal by product category in a single O(n) pass."""
    totals: dict[str, int] = {}
    for line in order.lines:
        cat = line.product.category
        totals[cat] = totals.get(cat, 0) + line.line_total().amount_yen
    return totals


def render_order_receipt(order: Order) -> str:
    """Render an aligned text receipt including category subtotals."""
    rows = [
        f"ORDER RECEIPT — {order.order_id} ({order.customer_name})",
        "-" * 58,
    ]
    for line in order.lines:
        p = line.product
        subtotal = line.line_total().format_yen()
        rows.append(
            f"{p.sku:<8} | {p.name:<18} | {p.category:<8} | "
            f"x{line.quantity:<2} | {subtotal:>8}"
        )
    rows.append("-" * 58)
    for category, subtotal_yen in sorted(totals_by_category(order).items()):
        rows.append(f"  Category {category:<12}: ¥{subtotal_yen:>7,}")
    rows.append("-" * 58)
    rows.append(f"TOTAL ({order.item_count()} items): ¥{order.total_yen():,}")
    return "\n".join(rows)


def main() -> None:
    mug = Product("sku-101", "Ceramic Mug", "Kitchen", Price(1800))
    kettle = Product("sku-105", "Pour-Over Kettle", "Kitchen", Price(6400))
    beans = Product("sku-204", "House Roast 250g", "Coffee", Price(1450))
    filter_pack = Product("sku-209", "Paper Filters", "Coffee", Price(550))

    order = Order("ord-9001", "Hana Sato")
    order.add_item(mug, 2)
    order.add_item(beans, 3)
    order.add_item(kettle, 1)
    order.add_item(filter_pack, 2)

    print(render_order_receipt(order))


if __name__ == "__main__":
    main()
