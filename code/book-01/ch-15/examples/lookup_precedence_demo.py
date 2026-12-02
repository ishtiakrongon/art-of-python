"""Proving attribute lookup precedence: Data > __dict__ > Non-Data."""


class DataDescriptor:
    """Implements BOTH __get__ and __set__ -> beats instance.__dict__."""

    def __get__(self, instance: object | None, owner: type) -> str:
        return "FROM DATA DESCRIPTOR"

    def __set__(self, instance: object, value: str) -> None:
        pass


class NonDataDescriptor:
    """Implements ONLY __get__ -> shadowed by instance.__dict__."""

    def __get__(self, instance: object | None, owner: type) -> str:
        return "FROM NON-DATA DESCRIPTOR"


class Probe:
    data_attr = DataDescriptor()
    non_data_attr = NonDataDescriptor()

    def __getattr__(self, name: str) -> str:
        # Runs ONLY when normal attribute lookup fails completely!
        return f"FALLBACK({name})"


def inspect_precedence() -> dict[str, str]:
    p = Probe()
    # Force-inject entries directly into p.__dict__ to test precedence
    p.__dict__["data_attr"] = "FROM INSTANCE DICT"
    p.__dict__["non_data_attr"] = "FROM INSTANCE DICT"
    return {
        "data_attr": p.data_attr,
        "non_data_attr": p.non_data_attr,
        "missing": p.does_not_exist,
    }


if __name__ == "__main__":
    for key, val in inspect_precedence().items():
        print(f"{key:<15} -> {val}")
