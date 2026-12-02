"""Using typing.Self, @overload, and TypedDict cleanly in Python 3.14."""

from typing import Literal, Self, TypedDict, overload


class RoomPayload(TypedDict):
    room_id: str
    floor: int
    occupied: bool


class QueryBuilder:
    def __init__(self) -> None:
        self.filters: list[str] = []

    def where(self, clause: str) -> Self:
        self.filters.append(clause)
        return self


class RoomQueryBuilder(QueryBuilder):
    def on_floor(self, floor: int) -> Self:
        return self.where(f"floor == {floor}")


@overload
def lookup_room(
    rooms: dict[str, RoomPayload],
    room_id: str,
    *,
    strict: Literal[True] = True,
) -> RoomPayload: ...


@overload
def lookup_room(
    rooms: dict[str, RoomPayload],
    room_id: str,
    *,
    strict: Literal[False],
) -> RoomPayload | None: ...


def lookup_room(
    rooms: dict[str, RoomPayload],
    room_id: str,
    *,
    strict: bool = True,
) -> RoomPayload | None:
    if strict:
        return rooms[room_id]
    return rooms.get(room_id)


if __name__ == "__main__":
    q = RoomQueryBuilder().where("occupied == False").on_floor(3)
    print("Builder type preserved:", type(q).__name__, q.filters)

    catalog: dict[str, RoomPayload] = {
        "R-301": {"room_id": "R-301", "floor": 3, "occupied": False}
    }
    found = lookup_room(catalog, "R-301", strict=True)
    missing = lookup_room(catalog, "R-999", strict=False)
    print("Strict lookup:", found["floor"], "| Optional:", missing)
