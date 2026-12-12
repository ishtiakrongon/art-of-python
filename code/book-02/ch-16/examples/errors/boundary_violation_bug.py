"""Debugging Lab: Boundary violations & missing UoW rollback in Capstone."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass
class LeakyBookCopy:
    """BUG #1: Domain entity directly imports json & writes to disk!"""

    copy_id: str
    branch: str
    state: str = "AVAILABLE"

    def save_directly_from_domain(self, path: Path) -> None:
        # Violation: domain logic coupled to filesystem & JSON format
        path.write_text(
            json.dumps(
                {
                    "copy_id": self.copy_id,
                    "branch": self.branch,
                    "state": self.state,
                }
            ),
            encoding="utf-8",
        )


def dispatch_transfer_without_uow(
    store: dict[str, LeakyBookCopy],
    reachable_branches: set[str],
    copy_id: str,
    destination: str,
) -> None:
    """BUG #2: Mutates and persists IN_TRANSIT without UoW rollback."""
    copy_item = store[copy_id]
    # Write #1 succeeds immediately with no transaction wrapper
    copy_item.state = "IN_TRANSIT"
    store[copy_id] = copy_item

    # Step #2 fails because destination branch is unreachable!
    if destination not in reachable_branches:
        raise LookupError(f"No route to isolated branch {destination!r}")


def trigger_domain_json_leak_bug(unwritable_dir: Path) -> None:
    """Reproduce domain-layer I/O crash leaking raw OSError."""
    copy_item = LeakyBookCopy("BK-999", "MAIN")
    # Passing a directory path instead of a file triggers raw OSError
    copy_item.save_directly_from_domain(unwritable_dir)


def trigger_unrolled_transfer_bug() -> None:
    """Reproduce copy left stranded IN_TRANSIT when routing fails."""
    store = {"BK-003": LeakyBookCopy("BK-003", "ART", state="AVAILABLE")}
    reachable = {"MAIN", "ENG", "SCI", "MED", "ART"}

    try:
        dispatch_transfer_without_uow(store, reachable, "BK-003", "ARCH")
    except LookupError:
        pass

    if store["BK-003"].state == "IN_TRANSIT":
        raise AssertionError(
            "Boundary/UoW bug: BK-003 stranded IN_TRANSIT after failed route!"
        )


if __name__ == "__main__":
    trigger_unrolled_transfer_bug()
