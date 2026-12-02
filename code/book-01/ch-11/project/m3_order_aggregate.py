"""Guided Project — Milestone 3: Order Entity With Safe default_factory."""

from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class Price:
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


@dataclass(slots=True)
class Product:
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
    product: Product
    quantity: int

    def __post_init__(self) -> None:
        if self.quantity <= 0:
            raise ValueError("quantity must be positive.")

    def line_total(self) -> Price:
        return self.product.unit_price.scale(self.quantity)


@dataclass(slots=True)
class Order:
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


def main() -> None:
    mug = Product("SKU-101", "Ceramic Mug", "Kitchen", Price(1800))
    beans = Product("SKU-204", "House Roast 250g", "Coffee", Price(1450))
    order = Order("ORD-9001", "Hana Sato")
    order.add_item(mug, 2)
    order.add_item(beans, 3)
    print(f"Order {order.order_id} total: ¥{order.total_yen():,}")


if __name__ == "__main__":
    main()
