"""Contrast _non_public convention vs. __name_mangling in Python."""


class WalletBox:
    def __init__(self, balance_yen: int, pin_code: str) -> None:
        self._balance_yen = balance_yen  # Non-public by convention
        self.__pin_code = pin_code  # Name-mangled to _WalletBox__pin_code


def main() -> None:
    box = WalletBox(10_000, "4821")
    print("box.__dict__ keys:", list(box.__dict__.keys()))
    print("Direct _balance_yen:", box._balance_yen)

    # Name mangling rewrites `__pin_code` to `_WalletBox__pin_code`:
    # It prevents accidental subclass attribute clashes—NOT a security wall!
    print("Mangled attribute exists?", hasattr(box, "_WalletBox__pin_code"))
    print("Plain __pin_code exists? ", hasattr(box, "__pin_code"))


if __name__ == "__main__":
    main()
