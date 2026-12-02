"""Covariance (Sequence), Invariance (list), and Contravariance (Callable)."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Animal:
    name: str


@dataclass(frozen=True, slots=True)
class Dog(Animal):
    breed: str

    def bark(self) -> str:
        return f"{self.name}: Woof!"


def count_animals(animals: Sequence[Animal]) -> int:
    """Covariant: Sequence is read-only, so list[Dog] is 100% safe here."""
    return len(animals)


def describe_animal(animal: Animal) -> str:
    return f"Animal({animal.name})"


def apply_to_dogs(
    dogs: Sequence[Dog],
    formatter: Callable[[Dog], str],
) -> list[str]:
    """Contravariant arg: Callable[[Animal], str] safely accepts any Dog."""
    return [formatter(dog) for dog in dogs]


if __name__ == "__main__":
    kennel: list[Dog] = [
        Dog("Mochi", "Shiba"),
        Dog("Pochi", "Akita"),
    ]
    print("Count via Sequence[Animal]:", count_animals(kennel))
    print(
        "Formatted via Animal fn:   ", apply_to_dogs(kennel, describe_animal)
    )
