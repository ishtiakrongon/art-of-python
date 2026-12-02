"""Debugging Lab: Mutable class attribute accidentally shared by instances."""


class BrokenStudent:
    # BUG: This single list lives on BrokenStudent.__dict__ and is shared
    # by EVERY instance that mutates `self.scores` in place!
    scores: list[int] = []

    def __init__(self, name: str) -> None:
        self.name = name

    def add_score(self, score: int) -> None:
        self.scores.append(score)


def trigger_bug() -> None:
    hana = BrokenStudent("Hana Sato")
    kenji = BrokenStudent("Kenji Mori")

    hana.add_score(95)
    hana.add_score(88)

    # Kenji never took a single exam, yet his scores list was mutated!
    assert kenji.scores == [], (
        f"Shared class list leaked Hana's scores into Kenji: {kenji.scores}"
    )


if __name__ == "__main__":
    trigger_bug()
