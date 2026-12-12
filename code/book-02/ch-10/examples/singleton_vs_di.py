"""Comparing immutable module defaults and Dependency Injection."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ReportSettings:
    currency_symbol: str = "¥"
    include_footer: bool = True


# Safe module-level default: immutable, so no caller can mutate it!
DEFAULT_SETTINGS = ReportSettings()


class RevenueBanner:
    def __init__(self, settings: ReportSettings = DEFAULT_SETTINGS) -> None:
        self._settings = settings

    def format_total(self, amount: int) -> str:
        line = f"Total: {self._settings.currency_symbol}{amount:,}"
        if self._settings.include_footer:
            return f"{line}\n-- Internal Finance Report --"
        return line


def main() -> None:
    tokyo_banner = RevenueBanner()
    usd_banner = RevenueBanner(
        ReportSettings(currency_symbol="$", include_footer=False)
    )
    print(tokyo_banner.format_total(185_000))
    print(usd_banner.format_total(1_250))


if __name__ == "__main__":
    main()
