"""Chapter 1 Debugging Lab: Intentionally buggy class (missing `self`).

Excluded from Pyright and verified via pytest.raises(TypeError).
"""


class BrokenEmployee:
    def __init__(self, name: str, hourly_rate: int, hours: int) -> None:
        self.name = name
        self.hourly_rate = hourly_rate
        self.hours = hours

    # BUG: Forgot `self` in the parameter list!
    def calculate_pay() -> int:
        return hourly_rate * hours


def trigger_bug() -> int:
    emp = BrokenEmployee("Hana Sato", 1600, 8)
    return emp.calculate_pay()
