"""Intentional Debugging Lab bug: undoing a MacroCommand in forward order."""

from __future__ import annotations


class StackReceiver:
    def __init__(self) -> None:
        self.items: list[int] = []


class PushCmd:
    def __init__(self, receiver: StackReceiver, value: int) -> None:
        self.receiver = receiver
        self.value = value

    def execute(self) -> None:
        self.receiver.items.append(self.value)

    def undo(self) -> None:
        self.receiver.items.pop()


class AddCmd:
    def __init__(self, receiver: StackReceiver) -> None:
        self.receiver = receiver
        self._saved: tuple[int, int] | None = None

    def execute(self) -> None:
        right = self.receiver.items.pop()
        left = self.receiver.items.pop()
        self._saved = (left, right)
        self.receiver.items.append(left + right)

    def undo(self) -> None:
        if self._saved is None:
            return
        self.receiver.items.pop()
        left, right = self._saved
        self.receiver.items.append(left)
        self.receiver.items.append(right)


class BrokenMacroCommand:
    """BUG: Undoes sub-commands in FORWARD order instead of REVERSE order!"""

    def __init__(self, commands: list[PushCmd | AddCmd]) -> None:
        self.commands = commands

    def execute(self) -> None:
        for cmd in self.commands:
            cmd.execute()

    def undo(self) -> None:
        # BUG: Must iterate over reversed(self.commands)!
        for cmd in self.commands:
            cmd.undo()


def trigger_forward_undo_corruption() -> list[int]:
    """Undoing [Push(3), Push(4), Add()] forward crashes or corrupts stack!"""
    state = StackReceiver()
    macro = BrokenMacroCommand(
        [PushCmd(state, 3), PushCmd(state, 4), AddCmd(state)]
    )
    macro.execute()  # state.items == [7]
    macro.undo()  # Push(3).undo() pops 7 -> []; Push(4).undo() -> IndexError!
    return state.items


if __name__ == "__main__":
    trigger_forward_undo_corruption()
