"""Chapter 10 Example: @runtime_checkable checks names, not signatures."""

from typing import Protocol, runtime_checkable


@runtime_checkable
class StoreProtocol(Protocol):
    def get(self, key: str) -> str | None: ...


class BadSignatureStore:
    """WRONG signature (missing `key` parameter), yet has a `get` method!"""

    def get(self) -> int:
        return 42


def is_runtime_store(candidate: object) -> bool:
    """@runtime_checkable ONLY checks that an attribute named `get` exists."""
    return isinstance(candidate, StoreProtocol)


def main() -> None:
    bad = BadSignatureStore()
    # Surprises many developers: returns True at runtime even though
    # BadSignatureStore.get() takes NO `key` parameter and returns int!
    print("Runtime isinstance result:", is_runtime_store(bad))


if __name__ == "__main__":
    main()
