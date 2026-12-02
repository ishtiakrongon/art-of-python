"""Chapter 1 Example 5: When a plain function beats a class."""


# Clean, direct, zero boilerplate: stateless input -> output.
def add_consumption_tax(amount_yen: int, rate_percent: int = 10) -> int:
    return amount_yen + (amount_yen * rate_percent) // 100


# Unnecessary OOP: a class holding no real state, wrapping one function.
class TaxCalculator:
    def compute(self, amount_yen: int, rate_percent: int = 10) -> int:
        return amount_yen + (amount_yen * rate_percent) // 100


if __name__ == "__main__":
    print("Function:", add_consumption_tax(12000))
    print("Class:   ", TaxCalculator().compute(12000))
