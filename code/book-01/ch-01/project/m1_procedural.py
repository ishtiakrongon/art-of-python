"""Guided Project — Milestone 1: Typed procedural payroll baseline.

Whole-yen, whole-hour fictional teaching model.
"""


def calculate_employee_pay(
    hourly_rate: int,
    hours_worked: int,
    allowance: int = 0,
) -> int:
    return hourly_rate * hours_worked + allowance


def main() -> None:
    hana_pay = calculate_employee_pay(1600, 8, allowance=1200)
    kenji_pay = calculate_employee_pay(1500, 6, allowance=800)
    total = hana_pay + kenji_pay

    print(f"Hana Sato:  ¥{hana_pay:,}")
    print(f"Kenji Mori: ¥{kenji_pay:,}")
    print(f"Total:      ¥{total:,}")


if __name__ == "__main__":
    main()
