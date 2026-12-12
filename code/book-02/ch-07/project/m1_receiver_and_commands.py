"""Milestone 1: CalculatorState receiver and reversible Command objects."""

from __future__ import annotations

from collections.abc import Callable
from typing import Protocol


class CalculatorError(Exception):
    """Base error for undoable postfix calculator operations."""


class StackUnderflowError(CalculatorError):
    """Raised when an operation needs more values than are on the stack."""


class Command(Protocol):
    """Structural contract for every executable and reversible command."""

    @property
    def description(self) -> str: ...

    def execute(self) -> None: ...

    def undo(self) -> None: ...


class CalculatorState:
    """Receiver holding the operand stack for Postfix evaluation."""

    def __init__(self) -> None:
        self._stack: list[int] = []

    @property
    def depth(self) -> int:
        return len(self._stack)

    def snapshot(self) -> tuple[int, ...]:
        return tuple(self._stack)

    def push(self, value: int) -> None:
        self._stack.append(value)

    def pop(self) -> int:
        if not self._stack:
            raise StackUnderflowError("Cannot pop from an empty stack.")
        return self._stack.pop()

    def peek(self) -> int:
        if not self._stack:
            raise StackUnderflowError("Cannot peek at an empty stack.")
        return self._stack[-1]


class PushValueCommand:
    """Pushes one integer onto CalculatorState and pops it on undo."""

    def __init__(self, state: CalculatorState, value: int) -> None:
        self._state = state
        self._value = value
        self._executed = False

    @property
    def description(self) -> str:
        return f"PUSH {self._value}"

    def execute(self) -> None:
        self._state.push(self._value)
        self._executed = True

    def undo(self) -> None:
        if not self._executed:
            return
        self._state.pop()
        self._executed = False


OPERATORS: dict[str, Callable[[int, int], int]] = {
    "+": lambda a, b: a + b,
    "-": lambda a, b: a - b,
    "*": lambda a, b: a * b,
    "//": lambda a, b: a // b,
}


class BinaryOpCommand:
    """Applies +, -, *, or // and saves popped operands for exact undo."""

    def __init__(self, state: CalculatorState, operator: str) -> None:
        if operator not in OPERATORS:
            raise ValueError(f"Unsupported operator: {operator!r}")
        self._state = state
        self._operator = operator
        self._saved_operands: tuple[int, int] | None = None

    @property
    def description(self) -> str:
        return f"OP {self._operator}"

    def execute(self) -> None:
        if self._state.depth < 2:
            raise StackUnderflowError(
                f"Operator {self._operator!r} requires 2 operands."
            )
        right = self._state.pop()
        left = self._state.pop()
        if self._operator == "//" and right == 0:
            # Restore stack cleanly before raising so state stays intact.
            self._state.push(left)
            self._state.push(right)
            raise ZeroDivisionError("Integer division by zero in postfix op.")
        result = OPERATORS[self._operator](left, right)
        self._saved_operands = (left, right)
        self._state.push(result)

    def undo(self) -> None:
        if self._saved_operands is None:
            return
        self._state.pop()
        left, right = self._saved_operands
        self._state.push(left)
        self._state.push(right)
        self._saved_operands = None


if __name__ == "__main__":
    calc = CalculatorState()
    c1 = PushValueCommand(calc, 3)
    c2 = PushValueCommand(calc, 4)
    c3 = BinaryOpCommand(calc, "+")
    for cmd in (c1, c2, c3):
        cmd.execute()
        print(f"{cmd.description:<8} -> stack={list(calc.snapshot())}")
    c3.undo()
    print(f"UNDO +   -> stack={list(calc.snapshot())}")
