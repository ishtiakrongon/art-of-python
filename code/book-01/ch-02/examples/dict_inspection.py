"""Inspect instance __dict__ vs. class __dict__."""

from typing import ClassVar


class Student:
    passing_score: ClassVar[int] = 60

    def __init__(self, name: str, student_id: str) -> None:
        self.name = name
        self.student_id = student_id
        self.scores: list[int] = []

    def add_score(self, score: int) -> None:
        self.scores.append(score)


def main() -> None:
    hana = Student("Hana Sato", "S-101")
    hana.add_score(92)
    kenji = Student("Kenji Mori", "S-102")

    print("hana.__dict__ :", hana.__dict__)
    print("kenji.__dict__:", kenji.__dict__)
    print(
        "'passing_score' in hana.__dict__:", "passing_score" in hana.__dict__
    )
    print(
        "'passing_score' in Student.__dict__:",
        "passing_score" in Student.__dict__,
    )
    print(
        "'add_score' in Student.__dict__:",
        "add_score" in Student.__dict__,
    )
    print("hana.passing_score ->", hana.passing_score)


if __name__ == "__main__":
    main()
