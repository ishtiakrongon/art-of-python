"""Debugging Lab (Intentional Bugs): list invariance & runtime type erasure."""

from dataclasses import dataclass


@dataclass
class Animal:
    name: str


@dataclass
class Dog(Animal):
    def bark(self) -> str:
        return f"{self.name}: Woof!"


@dataclass
class Cat(Animal):
    def meow(self) -> str:
        return f"{self.name}: Meow!"


class Box[T]:
    def __init__(self, item: T) -> None:
        self.item = item


def trigger_invariance_bug() -> list[str]:
    """Static type error: aliasing list[Dog] as list[Animal] allows Cat!"""
    dogs: list[Dog] = [Dog("Mochi")]
    # Pyright flags this exact assignment because list[T] is INVARIANT!
    animals: list[Animal] = dogs  # type: ignore
    animals.append(Cat("Tama"))
    # Runtime crash: dogs now secretly contains a Cat!
    return [dog.bark() for dog in dogs]


def trigger_runtime_erasure_bug() -> bool:
    """Generics are erased at runtime: isinstance(x, Box[int]) crashes!"""
    b = Box(42)
    return isinstance(b, Box[int])  # Raises TypeError at runtime!
