"""Sticky notes on objects: aliasing vs. rebinding."""


def main() -> None:
    # `cart_a` and `cart_b` are two sticky notes on the SAME list object.
    cart_a = ["Matcha", "Yuzu Tea"]
    cart_b = cart_a

    print("Before mutation — same object?", cart_a is cart_b)
    cart_b.append("Mochi")
    print("cart_a after cart_b.append:   ", cart_a)
    print("cart_b after cart_b.append:   ", cart_b)

    # Rebinding moves the sticky note `cart_b` onto a brand-new list;
    # `cart_a` still stays attached to the original list!
    cart_b = ["Sencha"]
    print("After rebind — same object?   ", cart_a is cart_b)
    print("cart_a:", cart_a)
    print("cart_b:", cart_b)


if __name__ == "__main__":
    main()
