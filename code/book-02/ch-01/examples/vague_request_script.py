"""Naive room service script with hidden implicit assumptions."""


def place_order_naive(
    room: str,
    menu: dict[str, int],
    items: list[tuple[str, int]],
) -> dict[str, str | int]:
    total = 0
    for item_name, qty in items:
        total += menu[item_name] * qty
    return {"room": room, "total_yen": total, "status": "accepted"}


def main() -> None:
    menu = {"ramen": 1600, "matcha_latte": 750}
    # Looks fine for the happy path...
    ok = place_order_naive("402", menu, [("ramen", 1), ("matcha_latte", 2)])
    print("Happy path:", ok)

    # ...but silently accepts zero quantity, invalid room, and quiet hours!
    weird = place_order_naive("", menu, [("ramen", 0)])
    print("Silent nonsense:", weird)


if __name__ == "__main__":
    main()
