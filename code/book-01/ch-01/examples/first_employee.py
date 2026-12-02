"""Chapter 1 Example 2: Your first typed Employee class."""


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

    def pay_slip(self) -> str:
        return f"{self.name} ({self.role}): ¥{self.calculate_pay():,}"


if __name__ == "__main__":
    hana = Employee("Hana Sato", "Front Desk", 1600, 8, allowance=1200)
    print(hana.pay_slip())
