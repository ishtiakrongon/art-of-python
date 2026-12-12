"""Intentional Debugging Lab: mutable Singleton leaking across tests."""

from __future__ import annotations


class ReportConfigSingleton:
    _instance: ReportConfigSingleton | None = None
    currency_symbol: str
    include_footer: bool

    def __new__(cls) -> ReportConfigSingleton:
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance.currency_symbol = "¥"
            cls._instance.include_footer = True
        return cls._instance


def format_revenue(amount: int) -> str:
    cfg = ReportConfigSingleton()
    line = f"Revenue: {cfg.currency_symbol}{amount:,}"
    if cfg.include_footer:
        return f"{line} [CONFIDENTIAL]"
    return line


def run_test_a_usd_export() -> str:
    # Test A mutates the global singleton to verify USD formatting...
    cfg = ReportConfigSingleton()
    cfg.currency_symbol = "$"
    cfg.include_footer = False
    return format_revenue(500)


def run_test_b_default_yen_export() -> str:
    # Test B assumes fresh defaults ("¥" and footer), but receives
    # Test A's polluted singleton state!
    return format_revenue(12000)


def trigger_bug() -> None:
    usd_output = run_test_a_usd_export()
    assert usd_output == "Revenue: $500"

    yen_output = run_test_b_default_yen_export()
    expected = "Revenue: ¥12,000 [CONFIDENTIAL]"
    if yen_output != expected:
        raise AssertionError(
            f"Singleton state leaked! Expected {expected!r}, "
            f"got {yen_output!r}"
        )
