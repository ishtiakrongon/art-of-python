"""Shallow immutability trap: frozen=True does not freeze inner lists."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class LeakyBundle:
    """Trap: frozen prevents rebinding `tags`, but the list stays mutable."""

    code: str
    tags: list[str]


@dataclass(frozen=True, slots=True)
class SafeBundle:
    """Fix: use an immutable tuple so the whole object is deeply hashable."""

    code: str
    tags: tuple[str, ...]


if __name__ == "__main__":
    leaky = LeakyBundle("BND-1", ["coffee"])
    leaky.tags.append("seasonal")  # Mutates in place despite frozen=True!
    print("Mutated leaky tags:", leaky.tags)

    safe = SafeBundle("BND-1", ("coffee", "seasonal"))
    print("Safe bundle hashable:", hash(safe) != 0)
