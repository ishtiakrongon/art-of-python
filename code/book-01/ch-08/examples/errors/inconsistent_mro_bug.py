"""Chapter 8 Debugging Lab (Bonus): Impossible MRO rejected at class creation.

If B inherits from A, then `class Bad(A, B)` asks Python to search A before B
AND B before A — a contradiction C3 Linearization rejects with TypeError.
"""


def trigger_inconsistent_mro() -> type:
    class A:
        pass

    class B(A):
        pass

    # C3 Linearization refuses to build an inconsistent hierarchy:
    class Bad(A, B):  # type: ignore[misc]
        pass

    return Bad


if __name__ == "__main__":
    trigger_inconsistent_mro()
