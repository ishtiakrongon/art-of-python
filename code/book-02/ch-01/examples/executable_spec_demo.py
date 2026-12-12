"""Demonstrating use-case preconditions and postconditions in code."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class OrderRequest:
    room_number: str
    item_code: str
    quantity: int
    request_hour: int


@dataclass(frozen=True, slots=True)
class OrderSummary:
    order_id: str
    room_number: str
    total_yen: int


def evaluate_request(
    req: OrderRequest,
    prices: dict[str, int],
    active_rooms: set[str],
    minimum_yen: int = 1200,
) -> OrderSummary:
    # Precondition 1: valid room
    if req.room_number not in active_rooms:
        raise ValueError(f"Unknown room: {req.room_number!r}")
    # Precondition 2: positive quantity
    if req.quantity <= 0:
        raise ValueError("Quantity must be at least 1.")
    # Precondition 3: menu item exists
    if req.item_code not in prices:
        raise ValueError(f"Unknown item code: {req.item_code!r}")
    # Precondition 4: minimum order subtotal
    total = prices[req.item_code] * req.quantity
    if total < minimum_yen:
        raise ValueError(
            f"Subtotal ¥{total:,} is below minimum ¥{minimum_yen:,}."
        )
    # Postcondition: deterministic positive summary
    return OrderSummary(
        order_id=f"RS-{req.room_number}-01",
        room_number=req.room_number,
        total_yen=total,
    )


def main() -> None:
    req = OrderRequest("402", "RAMEN", quantity=1, request_hour=19)
    summary = evaluate_request(req, {"RAMEN": 1600}, {"402", "510"})
    print(summary)


if __name__ == "__main__":
    main()
