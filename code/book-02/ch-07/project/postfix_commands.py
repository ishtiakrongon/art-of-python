"""Complete Reference: Undoable Postfix Expression Engine (Chapter 7)."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Protocol


class CalculatorError(Exception):
    """Base error for undoable postfix calculator operations."""


class StackUnderflowError(CalculatorError):
    """Raised when an operator or read needs more stack items than exist."""


class MalformedExpressionError(CalculatorError):
    """Raised on empty input, unknown tokens, or leftover stack operands."""


class Command(Protocol):
    """Structural contract for executable, reversible Command objects."""

    @property
    def description(self) -> str: ...

    def execute(self) -> None: ...

    def undo(self) -> None: ...


class CalculatorState:
    """Receiver encapsulating the LIFO integer operand stack."""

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


OPERATORS: dict[str, Callable[[int, int], int]] = {
    "+": lambda a, b: a + b,
    "-": lambda a, b: a - b,
    "*": lambda a, b: a * b,
    "//": lambda a, b: a // b,
}


class PushValueCommand:
    """Reversible command pushing one integer onto CalculatorState."""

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
    """Reversible binary operation (+, -, *, //) saving popped operands."""

    def __init__(self, state: CalculatorState, operator: str) -> None:
        if operator not in OPERATORS:
            raise MalformedExpressionError(
                f"Unsupported operator: {operator!r}"
            )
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
    """Composite command with atomic rollback and reverse-order undo."""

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
    """Invoker managing execution, Undo/Redo stacks, and audit history."""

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


def parse_postfix_commands(
    expression: str, state: CalculatorState
) -> list[Command]:
    """Compile whitespace-delimited postfix tokens into Command objects."""
    tokens = expression.split()
    if not tokens:
        raise MalformedExpressionError(
            "Postfix expression must not be empty."
        )
    commands: list[Command] = []
    for token in tokens:
        if token in OPERATORS:
            commands.append(BinaryOpCommand(state, token))
        else:
            try:
                number = int(token)
            except ValueError as exc:
                raise MalformedExpressionError(
                    f"Unknown postfix token: {token!r}"
                ) from exc
            commands.append(PushValueCommand(state, number))
    return commands


@dataclass(frozen=True, slots=True)
class EvaluationTrace:
    expression: str
    value: int
    steps: tuple[tuple[str, tuple[int, ...]], ...]


def evaluate_postfix(expression: str) -> EvaluationTrace:
    """Evaluate a postfix expression via CommandProcessor with full trace."""
    state = CalculatorState()
    processor = CommandProcessor()
    commands = parse_postfix_commands(expression, state)
    steps: list[tuple[str, tuple[int, ...]]] = []

    for cmd in commands:
        processor.execute(cmd)
        steps.append((cmd.description, state.snapshot()))

    if state.depth != 1:
        raise MalformedExpressionError(
            f"Expression ended with {state.depth} stack values (expected 1)."
        )
    return EvaluationTrace(
        expression=expression,
        value=state.peek(),
        steps=tuple(steps),
    )


def render_trace(trace: EvaluationTrace) -> str:
    lines = [f"Expression: {trace.expression}", "-" * 42]
    for step_no, (desc, stack) in enumerate(trace.steps, start=1):
        lines.append(f"{step_no:>2}. {desc:<10} | stack = {list(stack)}")
    lines.append("-" * 42)
    lines.append(f"Final Result: {trace.value}")
    return "\n".join(lines)


def main() -> None:
    trace = evaluate_postfix("3 4 + 2 *")
    print(render_trace(trace))

    # Demonstrate reversible MacroCommand on a billing formula:
    state = CalculatorState()
    proc = CommandProcessor()
    macro = MacroCommand(
        "stay_invoice",
        parse_postfix_commands("12000 3 * 1500 +", state),
    )
    proc.execute(macro)
    print(f"\nMacro executed -> stack={list(state.snapshot())}")
    proc.undo()
    print(f"Macro undone   -> stack={list(state.snapshot())}")
    proc.redo()
    print(f"Macro redone   -> stack={list(state.snapshot())}")


if __name__ == "__main__":
    main()
