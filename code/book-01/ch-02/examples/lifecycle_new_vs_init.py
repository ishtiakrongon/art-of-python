"""Trace __new__ (allocation) vs. __init__ (initialization)."""

from __future__ import annotations

from typing import Self


class TracedStudent:
    def __new__(cls, name: str, student_id: str) -> Self:
        instance = super().__new__(cls)
        print(f"1. __new__ allocated id={id(instance)}")
        print(f"   __dict__ right after __new__: {instance.__dict__}")
        return instance

    def __init__(self, name: str, student_id: str) -> None:
        print(f"2. __init__ received id={id(self)}")
        self.name = name
        self.student_id = student_id
        print(f"   __dict__ at end of __init__:  {self.__dict__}")


def main() -> None:
    hana = TracedStudent("Hana Sato", "S-101")
    print(f"3. Caller received id={id(hana)} -> {hana.name}")


if __name__ == "__main__":
    main()
