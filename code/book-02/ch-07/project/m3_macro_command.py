"""Milestone 3: Atomic MacroCommand with reverse-order rollback & undo."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Protocol


class CalculatorError(Exception):
    pass


class StackUnderflowError(CalculatorError):
    pass


class Command(Protocol):
    @property
    def description(self) -> str: ...

    def execute(self) -> None: ...

    def undo(self) -> None: ...


class CalculatorState:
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


OPERATORS: dict[str, Callable[[int, int], int]] = {
    "+": lambda a, b: a + b,
    "-": lambda a, b: a - b,
    "*": lambda a, b: a * b,
    "//": lambda a, b: a // b,
}


class PushValueCommand:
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


class BinaryOpCommand:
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


class MacroCommand:
    """Composite command executing atomically and undoing in reverse order."""

    def __init__(self, name: str, commands: Sequence[Command]) -> None:
        if not commands:
            raise ValueError("MacroCommand requires at least one command.")
        self._name = name
        self._commands = tuple(commands)
        self._executed = False

    @property
    def description(self) -> str:
        return f"MACRO({self._name}, steps={len(self._commands)})"

    def execute(self) -> None:
        completed: list[Command] = []
        try:
            for cmd in self._commands:
                cmd.execute()
                completed.append(cmd)
        except Exception:
            # Roll back partial execution in strict reverse order!
            for cmd in reversed(completed):
                cmd.undo()
            raise
        self._executed = True

    def undo(self) -> None:
        if not self._executed:
            return
        for cmd in reversed(self._commands):
            cmd.undo()
        self._executed = False


class CommandProcessor:
    def __init__(self) -> None:
        self._undo_stack: list[Command] = []
        self._redo_stack: list[Command] = []

    def execute(self, command: Command) -> None:
        command.execute()
        self._undo_stack.append(command)
        self._redo_stack.clear()

    def undo(self) -> bool:
        if not self._undo_stack:
            return False
        cmd = self._undo_stack.pop()
        cmd.undo()
        self._redo_stack.append(cmd)
        return True


if __name__ == "__main__":
    calc = CalculatorState()
    proc = CommandProcessor()
    proc.execute(PushValueCommand(calc, 12_000))
    tax_and_fee = MacroCommand(
        "add_10pct_tax_and_fee",
        [
            PushValueCommand(calc, 110),
            BinaryOpCommand(calc, "*"),
            PushValueCommand(calc, 100),
            BinaryOpCommand(calc, "//"),
            PushValueCommand(calc, 500),
            BinaryOpCommand(calc, "+"),
        ],
    )
    proc.execute(tax_and_fee)
    print("After macro:", list(calc.snapshot()))
    proc.undo()
    print("After macro undo:", list(calc.snapshot()))
