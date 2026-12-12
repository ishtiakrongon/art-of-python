"""Milestone 2: CommandProcessor invoker with Undo/Redo history stacks."""

from __future__ import annotations

from collections.abc import Callable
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


class CommandProcessor:
    """Invoker decoupling command scheduling and Undo/Redo from receiver."""

    def __init__(self) -> None:
        self._undo_stack: list[Command] = []
        self._redo_stack: list[Command] = []
        self._audit_log: list[str] = []

    @property
    def can_undo(self) -> bool:
        return bool(self._undo_stack)

    @property
    def can_redo(self) -> bool:
        return bool(self._redo_stack)

    @property
    def audit_log(self) -> tuple[str, ...]:
        return tuple(self._audit_log)

    def execute(self, command: Command) -> None:
        command.execute()
        self._undo_stack.append(command)
        # New branch invalidates previous redo timeline!
        self._redo_stack.clear()
        self._audit_log.append(f"EXEC {command.description}")

    def undo(self) -> bool:
        if not self._undo_stack:
            return False
        command = self._undo_stack.pop()
        command.undo()
        self._redo_stack.append(command)
        self._audit_log.append(f"UNDO {command.description}")
        return True

    def redo(self) -> bool:
        if not self._redo_stack:
            return False
        command = self._redo_stack.pop()
        command.execute()
        self._undo_stack.append(command)
        self._audit_log.append(f"REDO {command.description}")
        return True


if __name__ == "__main__":
    calc = CalculatorState()
    proc = CommandProcessor()
    for cmd in (
        PushValueCommand(calc, 3),
        PushValueCommand(calc, 4),
        BinaryOpCommand(calc, "+"),
        PushValueCommand(calc, 2),
        BinaryOpCommand(calc, "*"),
    ):
        proc.execute(cmd)
    print("Evaluated:", list(calc.snapshot()))
    proc.undo()
    print("After 1 undo:", list(calc.snapshot()))
    proc.redo()
    print("After 1 redo:", list(calc.snapshot()))
