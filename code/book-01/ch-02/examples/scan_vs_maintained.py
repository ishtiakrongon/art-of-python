"""Compare O(n) linear scan vs. O(1) maintained running aggregate."""


class ScanScoreBook:
    """Computes average by scanning every score on each query: O(n)."""

    def __init__(self) -> None:
        self.scores: list[int] = []

    def add_score(self, score: int) -> None:
        self.scores.append(score)  # O(1) amortized

    def average(self) -> float | None:
        if not self.scores:
            return None
        return sum(self.scores) / len(self.scores)  # O(n) scan


class CachedScoreBook:
    """Maintains a running sum so average() runs in O(1) time."""

    def __init__(self) -> None:
        self._scores: list[int] = []
        self._running_total: int = 0

    def add_score(self, score: int) -> None:
        self._scores.append(score)
        self._running_total += score  # Must stay in sync with _scores!

    def average(self) -> float | None:
        if not self._scores:
            return None
        return self._running_total / len(self._scores)  # O(1)


def main() -> None:
    scan_book = ScanScoreBook()
    cached_book = CachedScoreBook()
    for score in (84, 90, 96):
        scan_book.add_score(score)
        cached_book.add_score(score)
    print(f"Scan average:   {scan_book.average():.1f}")
    print(f"Cached average: {cached_book.average():.1f}")


if __name__ == "__main__":
    main()
