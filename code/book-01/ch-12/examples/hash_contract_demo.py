"""Why mutating a hashed key inside a dict or set makes it vanish."""


class MutableKey:
    """ANTI-PATTERN: mutable object implementing __hash__."""

    def __init__(self, code: str) -> None:
        self.code = code

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, MutableKey):
            return NotImplemented
        return self.code == other.code

    def __hash__(self) -> int:
        return hash(self.code)


def demonstrate_hash_corruption() -> tuple[bool, bool]:
    key = MutableKey("USD")
    vault: dict[MutableKey, int] = {key: 500}
    found_before = key in vault

    # Mutating `code` changes hash(key), stranding it in the old bucket!
    key.code = "JPY"
    found_after = key in vault
    return found_before, found_after


if __name__ == "__main__":
    before, after = demonstrate_hash_corruption()
    print("Found before mutation:", before)
    print("Found after mutation: ", after)
