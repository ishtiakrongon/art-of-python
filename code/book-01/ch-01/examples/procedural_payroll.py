"""Chapter 1 Example 1: Procedural payroll using plain dictionaries.

Fictional whole-yen teaching model (not Japanese statutory payroll).
"""


def calculate_pay(employee: dict[str, str | int]) -> int:
    hourly_rate = int(employee["hourly_rate"])
    hours_worked = int(employee["hours_worked"])
    allowance = int(employee["allowance"])
    return hourly_rate * hours_worked + allowance


def format_pay_slip(employee: dict[str, str | int]) -> str:
    total = calculate_pay(employee)
    return f"{employee['name']} ({employee['role']}): ¥{total:,}"


if __name__ == "__main__":
    hana: dict[str, str | int] = {
        "name": "Hana Sato",
        "role": "Front Desk",
        "hourly_rate": 1600,
        "hours_worked": 8,
        "allowance": 1200,
    }
    kenji: dict[str, str | int] = {
        "name": "Kenji Mori",
        "role": "Housekeeping",
        "hourly_rate": 1500,
        "hours_worked": 6,
        "allowance": 800,
    }

    print(format_pay_slip(hana))
    print(format_pay_slip(kenji))
