"""Composite Pattern + Pythonic yield from Iterator on a nested menu."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from typing import Protocol


class MenuComponent(Protocol):
    @property
    def name(self) -> str: ...
    def total_price(self) -> int: ...
    def __iter__(self) -> Iterator[MenuItem]: ...


@dataclass(frozen=True, slots=True)
class MenuItem:
    name: str
    price_yen: int

    def total_price(self) -> int:
        return self.price_yen

    def __iter__(self) -> Iterator[MenuItem]:
        yield self


class MenuGroup:
    def __init__(self, name: str, children: list[MenuComponent]) -> None:
        self.name = name
        self._children = list(children)

    def total_price(self) -> int:
        return sum(child.total_price() for child in self._children)

    def __iter__(self) -> Iterator[MenuItem]:
        for child in self._children:
            yield from child


def main() -> None:
    drinks = MenuGroup(
        "Drinks",
        [MenuItem("Matcha Latte", 650), MenuItem("Hojicha", 550)],
    )
    breakfast = MenuGroup(
        "Morning Set",
        [MenuItem("Tamago Sando", 900), drinks],
    )
    print(f"{breakfast.name} total: ¥{breakfast.total_price():,}")
    print("Items:", [item.name for item in breakfast])


if __name__ == "__main__":
    main()
