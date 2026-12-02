"""Conceptual reference cycle & how copy.deepcopy handles it with memo."""

from __future__ import annotations

import copy


class CartNode:
    def __init__(self, label: str) -> None:
        self.label = label
        self.linked: CartNode | None = None


def build_cycle() -> tuple[CartNode, CartNode]:
    node_a = CartNode("Primary Cart")
    node_b = CartNode("Wishlist")
    # Reference cycle: A points to B, and B points back to A!
    node_a.linked = node_b
    node_b.linked = node_a
    return node_a, node_b


def main() -> None:
    node_a, _ = build_cycle()
    # copy.deepcopy tracks visited object ids in an internal `memo` dict
    # so circular references do NOT cause infinite recursion!
    cloned_a = copy.deepcopy(node_a)

    assert cloned_a is not node_a
    assert cloned_a.linked is not None
    assert cloned_a.linked is not node_a.linked
    assert cloned_a.linked.linked is cloned_a
    print("Cycle cloned safely! cloned_a -> linked -> back to cloned_a.")


if __name__ == "__main__":
    main()
