"""Pattern Fever (Poltergeist classes) vs. Right-Sized Pythonic Design."""

from __future__ import annotations

from typing import Protocol


# --- ANTI-PATTERN: Pattern Fever (4 layers to format one string!) ---
class GreetingStrategy(Protocol):
    def greet(self, name: str) -> str: ...


class PoliteGreetingStrategy:
    def greet(self, name: str) -> str:
        return f"Welcome, {name}!"


class GreetingStrategyFactory:
    def create_default(self) -> GreetingStrategy:
        return PoliteGreetingStrategy()


class GreetingFacadeService:
    def __init__(self, factory: GreetingStrategyFactory) -> None:
        self._factory = factory

    def execute_greeting(self, name: str) -> str:
        return self._factory.create_default().greet(name)


# --- RIGHT-SIZED PYTHON: One clear function until real variation arrives ---
def format_welcome(name: str) -> str:
    cleaned = name.strip()
    if not cleaned:
        raise ValueError("Guest name must not be blank.")
    return f"Welcome, {cleaned}!"


def main() -> None:
    overbuilt = GreetingFacadeService(GreetingStrategyFactory())
    print(overbuilt.execute_greeting("Hana"))
    print(format_welcome("Hana"))


if __name__ == "__main__":
    main()
