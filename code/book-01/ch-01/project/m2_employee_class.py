"""Guided Project — Milestone 2: Bundling state and behavior in Employee."""


class Employee:
    def __init__(
        self,
        name: str,
        role: str,
        hourly_rate: int,
        hours_worked: int,
        allowance: int = 0,
    ) -> None:
        self.name = name
        self.role = role
        self.hourly_rate = hourly_rate
        self.hours_worked = hours_worked
        self.allowance = allowance

    def calculate_pay(self) -> int:
        return self.hourly_rate * self.hours_worked + self.allowance

    def format_line(self) -> str:
        return (
            f"{self.name:<12} | {self.role:<12} | "
            f"{self.hours_worked:>2}h | ¥{self.calculate_pay():>7,}"
        )


def main() -> None:
    hana = Employee("Hana Sato", "Front Desk", 1600, 8, allowance=1200)
    kenji = Employee("Kenji Mori", "Housekeeping", 1500, 6, allowance=800)

    print(hana.format_line())
    print(kenji.format_line())


if __name__ == "__main__":
    main()
