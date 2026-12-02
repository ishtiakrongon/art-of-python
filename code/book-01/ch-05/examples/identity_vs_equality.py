"""Contrast identity (`is`) vs. equality (`==`), and why `is None` wins."""


class Coupon:
    def __init__(self, code: str) -> None:
        self.code = code

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Coupon):
            return NotImplemented
        return self.code == other.code


def apply_discount(total_yen: int, coupon: Coupon | None = None) -> int:
    # Always test singletons like None with `is None` / `is not None`:
    # faster (pointer compare) and immune to custom __eq__ overrides!
    if coupon is None:
        return total_yen
    return max(0, total_yen - 500)


def main() -> None:
    list_a = [100, 200]
    list_b = [100, 200]
    list_alias = list_a

    print("list_a == list_b:    ", list_a == list_b)
    print("list_a is list_b:    ", list_a is list_b)
    print("list_a is list_alias:", list_a is list_alias)

    c1 = Coupon("WELCOME")
    c2 = Coupon("WELCOME")
    print("c1 == c2 (value):    ", c1 == c2)
    print("c1 is c2 (identity): ", c1 is c2)
    print("No coupon total:     ", apply_discount(2000))
    print("With coupon total:   ", apply_discount(2000, c1))


if __name__ == "__main__":
    main()
