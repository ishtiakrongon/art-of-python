"""Python 3.14 PEP 649: deferred evaluation of annotations without quotes."""

import annotationlib
from dataclasses import dataclass


@dataclass(slots=True)
class RoomNode:
    """Self-referential & forward-referenced types work without quotes!"""

    room_id: str
    next_room: RoomNode | None = None
    wing: WingTag | None = None


@dataclass(frozen=True, slots=True)
class WingTag:
    label: str


if __name__ == "__main__":
    n2 = RoomNode("R-202", wing=WingTag("East"))
    n1 = RoomNode("R-201", next_room=n2, wing=WingTag("East"))
    resolved = annotationlib.get_annotations(RoomNode)
    print(
        "Linked:",
        n1.room_id,
        "->",
        n1.next_room.room_id if n1.next_room else None,
    )
    print("Resolved annotations:", resolved)
