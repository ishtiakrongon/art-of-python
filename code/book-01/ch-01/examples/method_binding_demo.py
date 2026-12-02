"""Chapter 1 Example 4: How Python translates method calls under the hood."""

from first_employee import Employee


def main() -> None:
    hana = Employee("Hana Sato", "Front Desk", 1600, 8, allowance=1200)

    # These two calls execute the exact same function with the same argument.
    via_instance = hana.calculate_pay()
    via_class = Employee.calculate_pay(hana)

    print("Via instance:", via_instance)
    print("Via class:   ", via_class)
    assert via_instance == via_class == 14000


if __name__ == "__main__":
    main()
