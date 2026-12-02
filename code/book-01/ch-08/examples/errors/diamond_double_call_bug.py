"""Chapter 8 Debugging Lab: Direct parent calls cause double execution.

Intentional bug: PrefixBroken and ShoutBroken call `BaseFormatter.format_msg`
directly instead of using cooperative `super()`. In the diamond leaf class,
BaseFormatter runs TWICE — duplicating side effects (audit counter = 2)!
"""


class BaseFormatter:
    def __init__(self) -> None:
        self.base_calls = 0

    def format_msg(self, message: str) -> str:
        self.base_calls += 1
        return message.strip()


class PrefixBroken(BaseFormatter):
    def format_msg(self, message: str) -> str:
        # BUG: Hardcoded direct parent call bypasses C3 MRO!
        return f"[ALERT] {BaseFormatter.format_msg(self, message)}"


class SuffixBroken(BaseFormatter):
    def format_msg(self, message: str) -> str:
        # BUG: Also calls BaseFormatter directly!
        return f"{BaseFormatter.format_msg(self, message)}!"


class BrokenDiamondFormatter(PrefixBroken, SuffixBroken):
    def format_msg(self, message: str) -> str:
        # Manually chaining both non-cooperative parents runs Base twice!
        step1 = PrefixBroken.format_msg(self, message)
        return SuffixBroken.format_msg(self, step1)


def trigger_bug() -> str:
    fmt = BrokenDiamondFormatter()
    result = fmt.format_msg("  water leak in 305  ")
    if fmt.base_calls != 1:
        raise RuntimeError(
            f"Diamond double-call bug: BaseFormatter executed "
            f"{fmt.base_calls} times (expected 1). Output: {result!r}"
        )
    return result


if __name__ == "__main__":
    trigger_bug()
