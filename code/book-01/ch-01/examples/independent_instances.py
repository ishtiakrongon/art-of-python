"""Chapter 1 Example 3: Independent instances and object identity."""

from first_employee import Employee


def main() -> None:
    hana = Employee("Hana Sato", "Front Desk", 1600, 8, allowance=1200)
    kenji = Employee("Kenji Mori", "Housekeeping", 1500, 6, allowance=800)

    print("Same object?", hana is kenji)
    print("Hana before:", hana.pay_slip())
    print("Kenji before:", kenji.pay_slip())

    # Mutating Kenji's hours never touches Hana's state.
    kenji.hours_worked += 2

    print("Hana after: ", hana.pay_slip())
    print("Kenji after:", kenji.pay_slip())


if __name__ == "__main__":
    main()
