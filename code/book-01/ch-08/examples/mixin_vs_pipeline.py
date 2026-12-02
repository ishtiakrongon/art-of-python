"""Chapter 8 Example: Stateless Mixin vs. Explicit Composition Pipeline."""


class ReprMixin:
    """Good lightweight stateless mixin: adds a clean debug __repr__."""

    def __repr__(self) -> str:
        attrs = ", ".join(f"{k}={v!r}" for k, v in vars(self).items())
        return f"{type(self).__name__}({attrs})"


class RoomTag(ReprMixin):
    def __init__(self, room_id: str, floor: int) -> None:
        self.room_id = room_id
        self.floor = floor


class TrimStep:
    def apply(self, text: str) -> str:
        return text.strip()


class PrefixStep:
    def __init__(self, prefix: str) -> None:
        self.prefix = prefix

    def apply(self, text: str) -> str:
        return f"{self.prefix} {text}"


class SimplePipeline:
    """Explicit composition: step order is visible and easy to swap."""

    def __init__(self, steps: list[TrimStep | PrefixStep]) -> None:
        self._steps = list(steps)

    def run(self, text: str) -> str:
        current = text
        for step in self._steps:
            current = step.apply(current)
        return current


def main() -> None:
    tag = RoomTag("201", 2)
    print("Mixin repr:", repr(tag))

    pipe = SimplePipeline([TrimStep(), PrefixStep("[INFO]")])
    print("Pipeline:  ", pipe.run("  towels restocked  "))


if __name__ == "__main__":
    main()
