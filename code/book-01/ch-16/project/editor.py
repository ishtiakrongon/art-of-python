"""Guided Project — Complete Reference: Command-History Undo/Redo Text Editor.

Demonstrates:
- Generic Stack[T] ADT using PEP 695 type parameters and LIFO invariants.
- Immutable EditCommand value objects capturing before/after snapshots.
- Dual-stack undo/redo state machine with branch invalidation on new edits.
"""

from __future__ import annotations

from dataclasses import dataclass


class Stack[T]:
    """Typed LIFO stack encapsulating a private dynamic array."""

    def __init__(self) -> None:
        self._items: list[T] = []

    def push(self, item: T) -> None:
        """Push an item onto the top of the stack in amortized O(1) time."""
        self._items.append(item)

    def pop(self) -> T:
        """Pop and return the top item in O(1) time."""
        if not self._items:
            raise IndexError("Cannot pop from an empty stack.")
        return self._items.pop()

    def peek(self) -> T:
        """Inspect the top item without removing it in O(1) time."""
        if not self._items:
            raise IndexError("Cannot peek at an empty stack.")
        return self._items[-1]

    def clear(self) -> None:
        """Remove all items from the stack."""
        self._items.clear()

    def is_empty(self) -> bool:
        return len(self._items) == 0

    def __len__(self) -> int:
        return len(self._items)

    def __bool__(self) -> bool:
        return bool(self._items)


@dataclass(frozen=True, slots=True)
class EditCommand:
    """Immutable record of one reversible edit operation."""

    label: str
    before: str
    after: str


class TextEditor:
    """Plain-text buffer with full multi-step undo/redo command history."""

    def __init__(self, initial_text: str = "") -> None:
        self._text = initial_text
        self._undo_stack: Stack[EditCommand] = Stack()
        self._redo_stack: Stack[EditCommand] = Stack()

    @property
    def text(self) -> str:
        return self._text

    @property
    def can_undo(self) -> bool:
        return not self._undo_stack.is_empty()

    @property
    def can_redo(self) -> bool:
        return not self._redo_stack.is_empty()

    @property
    def undo_depth(self) -> int:
        return len(self._undo_stack)

    @property
    def redo_depth(self) -> int:
        return len(self._redo_stack)

    def _apply(self, label: str, new_text: str) -> EditCommand:
        command = EditCommand(label=label, before=self._text, after=new_text)
        self._undo_stack.push(command)
        # Invariant: a new edit starts a fresh timeline; invalidate redo.
        self._redo_stack.clear()
        self._text = new_text
        return command

    def insert(self, snippet: str) -> EditCommand:
        """Append non-empty text to the document and record history."""
        if not snippet:
            raise ValueError("Inserted snippet must not be empty.")
        return self._apply(f"insert({snippet!r})", self._text + snippet)

    def delete_last(self, count: int) -> EditCommand:
        """Delete the final `count` characters and record history."""
        if count <= 0:
            raise ValueError("Delete count must be positive.")
        if count > len(self._text):
            raise ValueError(
                f"Cannot delete {count} chars from "
                f"document of length {len(self._text)}."
            )
        removed = self._text[-count:]
        new_text = self._text[:-count]
        return self._apply(f"delete_last({count}, {removed!r})", new_text)

    def undo(self) -> EditCommand:
        """Revert the most recent edit and push it onto the redo stack."""
        if not self.can_undo:
            raise IndexError("Nothing to undo.")
        command = self._undo_stack.pop()
        self._text = command.before
        self._redo_stack.push(command)
        return command

    def redo(self) -> EditCommand:
        """Re-apply the most recently undone edit."""
        if not self.can_redo:
            raise IndexError("Nothing to redo.")
        command = self._redo_stack.pop()
        self._text = command.after
        self._undo_stack.push(command)
        return command

    def status_line(self) -> str:
        return (
            f"text={self._text!r:<28} | "
            f"undo={self.undo_depth} | redo={self.redo_depth}"
        )


def main() -> None:
    editor = TextEditor()
    steps = [
        ("insert 'Check-in: '", lambda: editor.insert("Check-in: ")),
        ("insert 'Room 302'", lambda: editor.insert("Room 302")),
        ("delete_last(3)", lambda: editor.delete_last(3)),
        ("insert '405'", lambda: editor.insert("405")),
        ("undo()", editor.undo),
        ("undo()", editor.undo),
        ("redo()", editor.redo),
        ("insert '510' (clears redo)", lambda: editor.insert("510")),
    ]
    print("COMMAND-HISTORY TEXT EDITOR TRACE")
    print("-" * 74)
    for description, action in steps:
        action()
        print(f"{description:<26} -> {editor.status_line()}")


if __name__ == "__main__":
    main()
