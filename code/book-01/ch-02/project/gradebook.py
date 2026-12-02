"""Guided Project — Complete Reference: Student Gradebook & Transcripts.

Demonstrates class-level policy attributes (`school_name`, `passing_score`),
independent per-instance state (`scores`), empty-scores guards, and clean
O(n) cohort aggregation.
"""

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

    def gpa(self) -> float | None:
        grade_points = {"A": 4.0, "B": 3.0, "C": 2.0, "D": 1.0, "F": 0.0}
        return grade_points.get(self.letter_grade())

    def is_passing(self) -> bool:
        avg = self.average()
        return avg is not None and avg >= self.passing_score

    def format_line(self) -> str:
        avg = self.average()
        avg_text = f"{avg:5.1f}" if avg is not None else "  N/A"
        gpa_val = self.gpa()
        gpa_text = f"{gpa_val:.1f}" if gpa_val is not None else "N/A"
        status = "PASS" if self.is_passing() else "FAIL"
        return (
            f"{self.student_id:<6} | {self.name:<12} | "
            f"{len(self.scores):>2} exams | avg {avg_text} | "
            f"{self.letter_grade():<3} | GPA {gpa_text:<3} | {status}"
        )


def cohort_average(students: list[Student]) -> float | None:
    """Return the mean of all graded students' averages, or None."""
    averages = [
        avg for student in students if (avg := student.average()) is not None
    ]
    if not averages:
        return None
    return sum(averages) / len(averages)


def passing_count(students: list[Student]) -> int:
    return sum(1 for student in students if student.is_passing())


def render_transcript_report(students: list[Student]) -> str:
    header = (
        f"{Student.school_name.upper()} — TRANSCRIPT SUMMARY "
        f"(Pass >= {Student.passing_score})"
    )
    divider = "-" * 68
    lines = [header, divider]
    for student in students:
        lines.append(student.format_line())
    lines.append(divider)

    mean = cohort_average(students)
    mean_text = f"{mean:.1f}" if mean is not None else "N/A"
    lines.append(
        f"COHORT: {len(students)} students | "
        f"Passing: {passing_count(students)} | "
        f"Graded Mean: {mean_text}"
    )
    return "\n".join(lines)


def main() -> None:
    hana = Student("Hana Sato", "S-101")
    for score in (94, 88, 91):
        hana.add_score(score)

    kenji = Student("Kenji Mori", "S-102")
    for score in (68, 72, 70):
        kenji.add_score(score)

    ren = Student("Ren Kato", "S-103")
    for score in (52, 58):
        ren.add_score(score)

    yuki = Student("Yuki Tanaka", "S-104")

    print(render_transcript_report([hana, kenji, ren, yuki]))


if __name__ == "__main__":
    main()
