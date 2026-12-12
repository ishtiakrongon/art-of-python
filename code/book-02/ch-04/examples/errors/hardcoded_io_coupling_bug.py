"""Intentional Bug: Hardcoding file I/O inside domain service pollutes disk."""

import tempfile
from pathlib import Path


class HardcodedDomainNotifier:
    """BUG: Creates a concrete file transport directly inside send_alert()."""

    def __init__(self, log_dir: Path) -> None:
        self._log_dir = log_dir

    def send_alert(self, recipient: str, message: str) -> str:
        # BUG: Domain policy is fused to disk I/O — cannot swap for a fake!
        target = self._log_dir / "unwanted_prod_alerts.log"
        with target.open("a", encoding="utf-8") as handle:
            handle.write(f"{recipient}: {message}\n")
        return str(target)


def trigger_bug(work_dir: Path | None = None) -> None:
    if work_dir is None:
        with tempfile.TemporaryDirectory() as tmp:
            trigger_bug(Path(tmp))
        return

    service = HardcodedDomainNotifier(work_dir)
    written_file = Path(service.send_alert("ops@hotel.jp", "Test alert"))
    if written_file.exists():
        raise AssertionError(
            f"Unit test polluted real disk with {written_file.name}!"
        )


if __name__ == "__main__":
    trigger_bug()
