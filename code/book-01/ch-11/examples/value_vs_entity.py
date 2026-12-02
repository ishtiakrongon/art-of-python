"""Value Objects (equality by value) vs. Entities (identity by ID)."""

from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class Price:
    """Value Object: defined by attributes, immutable & hashable."""

    amount_yen: int
    currency: str = "JPY"


@dataclass(slots=True)
class Product:
    """Entity: identity is anchored to sku even if name or price changes."""

    sku: str
    name: str = field(compare=False)
    unit_price: Price = field(compare=False)


if __name__ == "__main__":
    # Value Objects with identical values are interchangeable
    a = Price(2500)
    b = Price(2500)
    print("Prices equal?", a == b)
    print("Unique prices in set:", len({a, b}))

    # Entities with the same SKU match even after repricing
    mug_v1 = Product("SKU-101", "Ceramic Mug", Price(1800))
    mug_v2 = Product("SKU-101", "Ceramic Mug (2026)", Price(2000))
    kettle = Product("SKU-205", "Pour-Over Kettle", Price(6400))
    print("Same product SKU?", mug_v1 == mug_v2)
    print("Different SKU?", mug_v1 == kettle)
