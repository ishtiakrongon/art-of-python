"""Demonstrate why `isinstance(True, int)` is True and how to guard it."""


def require_whole_yen(amount: object, *, field: str = "amount") -> int:
    """Accept exact `int` values only — explicitly rejecting `bool`."""
    if isinstance(amount, bool) or not isinstance(amount, int):
        raise TypeError(
            f"{field} must be a whole-yen int, got {type(amount).__name__}."
        )
    if amount <= 0:
        raise ValueError(f"{field} must be positive, got {amount}.")
    return amount


def main() -> None:
    print("issubclass(bool, int):", issubclass(bool, int))
    print("isinstance(True, int):", isinstance(True, int))
    print("1000 + True          :", 1000 + True)

    for sample in (500, True, 12.5, "500"):
        try:
            validated = require_whole_yen(sample)
            print(f"Accepted {sample!r} -> ¥{validated}")
        except (TypeError, ValueError) as exc:
            print(f"Rejected {sample!r} -> {type(exc).__name__}: {exc}")


if __name__ == "__main__":
    main()
