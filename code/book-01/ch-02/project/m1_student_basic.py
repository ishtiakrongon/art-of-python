"""Guided Project — Milestone 1: Basic independent Student records."""


class Student:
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


def main() -> None:
    hana = Student("Hana Sato", "S-101")
    hana.add_score(92)
    hana.add_score(88)

    kenji = Student("Kenji Mori", "S-102")
    kenji.add_score(74)

    print(f"{hana.name}: {hana.scores} -> avg={hana.average():.1f}")
    print(f"{kenji.name}: {kenji.scores} -> avg={kenji.average():.1f}")


if __name__ == "__main__":
    main()
