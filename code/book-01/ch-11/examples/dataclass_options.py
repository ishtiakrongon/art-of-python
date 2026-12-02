"""Demonstrating frozen, slots, kw_only, default_factory, and replace."""

from dataclasses import dataclass, field, replace


@dataclass(frozen=True, slots=True, kw_only=True)
class ShippingLabel:
    recipient: str
    postal_code: str
    priority: bool = False

    def __post_init__(self) -> None:
        if not self.recipient.strip():
            raise ValueError("recipient must not be blank.")
        if len(self.postal_code.strip()) < 5:
            raise ValueError("postal_code must have at least 5 characters.")


@dataclass(slots=True)
class ShipmentBatch:
    batch_id: str
    labels: list[ShippingLabel] = field(default_factory=list)


if __name__ == "__main__":
    base_label = ShippingLabel(recipient="Hana Sato", postal_code="100-0001")
    express_label = replace(base_label, priority=True)

    batch_a = ShipmentBatch("B-01")
    batch_b = ShipmentBatch("B-02")
    batch_a.labels.append(express_label)

    print("Base:", base_label)
    print("Express:", express_label)
    print("Batch A count:", len(batch_a.labels))
    print("Batch B count:", len(batch_b.labels))
