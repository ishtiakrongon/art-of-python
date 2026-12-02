"""__new__ for immutable subclasses & __init_subclass__ over metaclasses."""


class PositiveInt(int):
    """Immutable int subclass validated in __new__ before object creation."""

    def __new__(cls, value: int) -> PositiveInt:
        if isinstance(value, bool) or value <= 0:
            raise ValueError(f"PositiveInt requires > 0, got {value!r}")
        return super().__new__(cls, value)


class ExportPlugin:
    """Base class using __init_subclass__ instead of a custom metaclass."""

    registry: dict[str, type[ExportPlugin]] = {}

    def __init_subclass__(cls, *, fmt: str, **kwargs: object) -> None:
        super().__init_subclass__(**kwargs)
        ExportPlugin.registry[fmt] = cls


class CsvExporter(ExportPlugin, fmt="csv"):
    pass


class JsonExporter(ExportPlugin, fmt="json"):
    pass


if __name__ == "__main__":
    n = PositiveInt(5)
    print("PositiveInt:", n, "n + 3 =", n + 3)
    print("Registered plugins:", sorted(ExportPlugin.registry.keys()))
