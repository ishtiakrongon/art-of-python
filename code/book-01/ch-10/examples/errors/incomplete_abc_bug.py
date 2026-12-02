"""Chapter 10 Debugging Lab: Instantiating an ABC with missing methods.

Intentional bug: IncompleteStore inherits from AbstractStore and implements
`get` and `set`, but forgets `delete`. Python raises TypeError the instant
anyone attempts to instantiate IncompleteStore!
"""

from abc import ABC, abstractmethod


class AbstractStore(ABC):
    @abstractmethod
    def get(self, key: str) -> str | None:
        pass

    @abstractmethod
    def set(self, key: str, value: str) -> None:
        pass

    @abstractmethod
    def delete(self, key: str) -> bool:
        pass


class IncompleteStore(AbstractStore):
    def __init__(self) -> None:
        self._data: dict[str, str] = {}

    def get(self, key: str) -> str | None:
        return self._data.get(key)

    def set(self, key: str, value: str) -> None:
        self._data[key] = value

    # BUG: Forgot to implement `delete(self, key: str) -> bool`!


def trigger_bug() -> IncompleteStore:
    # Raises TypeError: Can't instantiate abstract class IncompleteStore
    return IncompleteStore()  # type: ignore[abstract]


if __name__ == "__main__":
    trigger_bug()
