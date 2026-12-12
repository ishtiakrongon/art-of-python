"""Intentional Debugging Lab bug: mutating state BEFORE checking guard."""

from __future__ import annotations


class BuggyRental:
    """BUG: Swaps state to CHECKED_OUT before validating borrower match!"""

    def __init__(self, asset_id: str, reserved_by: str) -> None:
        self.asset_id = asset_id
        self.state = "RESERVED"
        self.reserved_by = reserved_by

    def checkout(self, member_id: str) -> None:
        # BUG: Mutated self.state BEFORE validating the precondition guard!
        self.state = "CHECKED_OUT"
        if member_id != self.reserved_by:
            raise PermissionError(
                f"{member_id} cannot pick up reservation for "
                f"{self.reserved_by}."
            )


def demonstrate_half_mutated_state() -> tuple[str, str]:
    """Unauthorized checkout raises PermissionError—yet state is CORRUPTED!"""
    rental = BuggyRental("PROJ-07", reserved_by="M-101")
    error_message = ""
    try:
        rental.checkout("M-999")
    except PermissionError as exc:
        error_message = str(exc)
    # Caller expects state to still be 'RESERVED', but it became 'CHECKED_OUT'!
    return rental.state, error_message


if __name__ == "__main__":
    final_state, err = demonstrate_half_mutated_state()
    print("Raised:", err)
    print("Corrupted state after failed checkout:", final_state)
