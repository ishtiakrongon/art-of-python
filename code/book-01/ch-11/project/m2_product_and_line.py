"""Guided Project — Milestone 2: Product Entity & OrderLine Value Object."""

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
    """Entity whose identity is determined by its SKU."""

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
    """Immutable snapshot of a product and quantity purchased."""

    product: Product
    quantity: int

    def __post_init__(self) -> None:
        if self.quantity <= 0:
            raise ValueError("quantity must be positive.")

    def line_total(self) -> Price:
        return self.product.unit_price.scale(self.quantity)


def main() -> None:
    mug = Product("sku-101", "Ceramic Mug", "Kitchen", Price(1800))
    line = OrderLine(mug, 2)
    total_yen = line.line_total().amount_yen
    print(f"{line.product.sku}: {line.quantity}x = ¥{total_yen:,}")


if __name__ == "__main__":
    main()
