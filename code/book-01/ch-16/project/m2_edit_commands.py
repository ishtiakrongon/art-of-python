"""Milestone 2: EditCommand snapshots and single-stack undo."""

from __future__ import annotations

from dataclasses import dataclass


class Stack[T]:
    """Typed LIFO stack encapsulating a private dynamic array."""

    def __init__(self) -> None:
        self._items: list[T] = []

    def push(self, item: T) -> None:
        self._items.append(item)

    def pop(self) -> T:
        if not self._items:
            raise IndexError("Stack is empty.")
        return self._items.pop()

    def peek(self) -> T:
        if not self._items:
            raise IndexError("Stack is empty.")
        return self._items[-1]

    def clear(self) -> None:
        self._items.clear()

    def is_empty(self) -> bool:
        return not self._items

    def __len__(self) -> int:
        return len(self._items)


@dataclass(frozen=True, slots=True)
class EditCommand:
    """Immutable snapshot of a single reversible document edit."""

    label: str
    before: str
    after: str


class TextEditor:
    """Minimal editor supporting insert and single-stack undo."""

    def __init__(self, initial_text: str = "") -> None:
        self._text = initial_text
        self._undo_stack: Stack[EditCommand] = Stack()

    @property
    def text(self) -> str:
        return self._text

    def insert(self, snippet: str) -> None:
        if not snippet:
            raise ValueError("Cannot insert an empty string.")
        before = self._text
        after = before + snippet
        self._undo_stack.push(
            EditCommand(
                label=f"insert({snippet!r})", before=before, after=after
            )
        )
        self._text = after

    def undo(self) -> EditCommand:
        if self._undo_stack.is_empty():
            raise IndexError("Nothing to undo.")
        command = self._undo_stack.pop()
        self._text = command.before
        return command


def main() -> None:
    ed = TextEditor()
    ed.insert("Room 302: ")
    ed.insert("Fresh linens")
    print("Current:", repr(ed.text))
    undone = ed.undo()
    print(f"Undid {undone.label} -> {ed.text!r}")


if __name__ == "__main__":
    main()
