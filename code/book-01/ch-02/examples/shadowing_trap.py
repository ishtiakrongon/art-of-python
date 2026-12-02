"""Demonstrate the class-attribute shadowing trap."""


class Student:
    passing_score: int = 60

    def __init__(self, name: str) -> None:
        self.name = name


def demonstrate_shadowing() -> tuple[int, int, int]:
    hana = Student("Hana Sato")
    kenji = Student("Kenji Mori")

    # Trap: assigning through an instance creates an INSTANCE attribute
    # on `hana` instead of changing `Student.passing_score`.
    hana.passing_score = 70

    # Updating the class policy later affects Kenji, but NOT Hana!
    Student.passing_score = 65
    return hana.passing_score, kenji.passing_score, Student.passing_score


def main() -> None:
    hana_val, kenji_val, class_val = demonstrate_shadowing()
    print(f"Hana sees:    {hana_val} (shadowed on instance!)")
    print(f"Kenji sees:   {kenji_val} (falls back to class)")
    print(f"Class value:  {class_val}")


if __name__ == "__main__":
    main()
