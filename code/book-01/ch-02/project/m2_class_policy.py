"""Guided Project — Milestone 2: Class-level policy & empty-scores guard."""

from typing import ClassVar


class Student:
    school_name: ClassVar[str] = "Sakura Academy"
    passing_score: ClassVar[int] = 60

    def __init__(self, name: str, student_id: str) -> None:
        if not name.strip():
            raise ValueError("Student name must not be empty.")
        if not student_id.strip():
            raise ValueError("Student ID must not be empty.")
        self.name = name.strip()
        self.student_id = student_id.strip()
        self.scores: list[int] = []

    def add_score(self, score: int) -> None:
        if not 0 <= score <= 100:
            raise ValueError("Score must be between 0 and 100.")
        self.scores.append(score)

    def average(self) -> float | None:
        if not self.scores:
            return None
        return sum(self.scores) / len(self.scores)

    def letter_grade(self) -> str:
        avg = self.average()
        if avg is None:
            return "N/A"
        if avg >= 90:
            return "A"
        if avg >= 80:
            return "B"
        if avg >= 70:
            return "C"
        if avg >= self.passing_score:
            return "D"
        return "F"

    def is_passing(self) -> bool:
        avg = self.average()
        if avg is None:
            return False
        return avg >= self.passing_score


def main() -> None:
    hana = Student("Hana Sato", "S-101")
    for score in (94, 88, 91):
        hana.add_score(score)

    yuki = Student("Yuki Tanaka", "S-103")
    print(f"{hana.name}: {hana.letter_grade()} (pass={hana.is_passing()})")
    print(f"{yuki.name}: {yuki.letter_grade()} (pass={yuki.is_passing()})")


if __name__ == "__main__":
    main()
