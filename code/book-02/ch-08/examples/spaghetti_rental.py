"""Anti-pattern: tangled if/elif status checks scattered across methods."""

from __future__ import annotations


class SpaghettiRental:
    """Every method duplicates status-string conditionals."""

    def __init__(self, asset_id: str) -> None:
        self.asset_id = asset_id
        self.status = "available"
        self.borrower: str | None = None

    def reserve(self, member_id: str) -> None:
        if self.status == "available":
            self.borrower = member_id
            self.status = "reserved"
        elif self.status == "reserved":
            raise RuntimeError("Already reserved.")
        elif self.status == "checked_out":
            raise RuntimeError("Currently checked out.")
        else:
            raise RuntimeError(f"Cannot reserve in state {self.status!r}.")

    def checkout(self, member_id: str) -> None:
        if self.status == "reserved":
            if member_id != self.borrower:
                raise ValueError("Reserved by a different member.")
            self.status = "checked_out"
        elif self.status == "available":
            raise RuntimeError("Must reserve before checkout.")
        else:
            raise RuntimeError(f"Cannot checkout in state {self.status!r}.")


if __name__ == "__main__":
    cam = SpaghettiRental("CAM-01")
    cam.reserve("M-101")
    cam.checkout("M-101")
    print(f"{cam.asset_id}: status={cam.status}, borrower={cam.borrower}")
