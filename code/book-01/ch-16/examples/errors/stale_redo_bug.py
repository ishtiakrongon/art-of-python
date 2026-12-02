"""Debugging Lab: Forgetting to clear redo_stack on a new edit after undo."""

from __future__ import annotations


class BrokenEditor:
    """BUG: Leaves stale entries on _redo_stack after branching history."""

    def __init__(self) -> None:
        self._text = ""
        self._undo_stack: list[str] = []
        self._redo_stack: list[str] = []

    @property
    def text(self) -> str:
        return self._text

    def insert(self, snippet: str) -> None:
        self._undo_stack.append(self._text)
        self._text += snippet
        # BUG: Missing `self._redo_stack.clear()`!

    def undo(self) -> None:
        if not self._undo_stack:
            raise IndexError("Nothing to undo.")
        self._redo_stack.append(self._text)
        self._text = self._undo_stack.pop()

    def redo(self) -> None:
        if not self._redo_stack:
            raise IndexError("Nothing to redo.")
        self._undo_stack.append(self._text)
        self._text = self._redo_stack.pop()


def trigger_bug() -> str:
    editor = BrokenEditor()
    editor.insert("Hello ")
    editor.insert("Tokyo")  # text = "Hello Tokyo"
    editor.undo()  # text = "Hello ", redo_stack = ["Hello Tokyo"]
    editor.insert("Kyoto")  # New branch! text = "Hello Kyoto"

    # Calling redo() now should fail with IndexError (no redo branch left),
    # but the stale snapshot overwrites our new Kyoto edit!
    editor.redo()
    if editor.text != "Hello Kyoto":
        raise AssertionError(
            "History corrupted! Expected 'Hello Kyoto', "
            f"got stale snapshot {editor.text!r}"
        )
    return editor.text


if __name__ == "__main__":
    trigger_bug()
