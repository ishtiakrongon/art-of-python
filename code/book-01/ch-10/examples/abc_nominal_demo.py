"""Chapter 10 Example: Nominal subtyping with abc.ABC & @abstractmethod."""

from abc import ABC, abstractmethod
from typing import override


class BaseKeyValueStore(ABC):
    """Nominal contract: subclasses MUST explicitly inherit and implement."""

    @abstractmethod
    def get(self, key: str) -> str | None:
        """Return stored value or None if absent."""

    @abstractmethod
    def set(self, key: str, value: str) -> None:
        """Persist value under key."""

    def get_or_default(self, key: str, default: str) -> str:
        """Concrete helper shared by every subclass of BaseKeyValueStore."""
        value = self.get(key)
        return default if value is None else value


class DictStore(BaseKeyValueStore):
    def __init__(self) -> None:
        self._data: dict[str, str] = {}

    @override
    def get(self, key: str) -> str | None:
        return self._data.get(key)

    @override
    def set(self, key: str, value: str) -> None:
        self._data[key] = value


def main() -> None:
    store = DictStore()
    store.set("201", "Extra pillows requested")
    print("201:", store.get_or_default("201", "None"))
    print("202:", store.get_or_default("202", "No note"))
    print("isinstance(ABC):", isinstance(store, BaseKeyValueStore))


if __name__ == "__main__":
    main()
