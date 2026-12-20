"""Intentional bugs: stale cache after DB update & secret leaked to logs."""

from __future__ import annotations

import json
import sqlite3


def trigger_stale_cache_bug() -> None:
    """BUG 1: Updates SQLite rate without invalidating the read cache."""
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE rooms (id TEXT PRIMARY KEY, rate_yen INTEGER)")
    conn.execute("INSERT INTO rooms (id, rate_yen) VALUES ('301', 18000)")
    conn.commit()

    cache: dict[str, int] = {}

    def get_rate(room_id: str) -> int:
        if room_id in cache:
            return cache[room_id]
        rate = int(
            conn.execute(
                "SELECT rate_yen FROM rooms WHERE id = ?", (room_id,)
            ).fetchone()[0]
        )
        cache[room_id] = rate
        return rate

    def buggy_update_rate(room_id: str, new_rate: int) -> None:
        conn.execute(
            "UPDATE rooms SET rate_yen = ? WHERE id = ?", (new_rate, room_id)
        )
        conn.commit()
        # Missing: cache.pop(room_id, None)

    assert get_rate("301") == 18_000
    buggy_update_rate("301", 24_000)
    served = get_rate("301")
    conn.close()

    if served != 24_000:
        raise AssertionError(
            f"Stale cache served! DB has 24000 but caller received {served}."
        )


def trigger_secret_leak_bug() -> None:
    """BUG 2: Serializes raw config dict including signing_secret to logs."""
    raw_config = {
        "env": "production",
        "db_path": "/var/lib/ops/hotel.db",
        "signing_secret": "sk_live_SUPER_SECRET_9999",
    }
    # Naive logging dumps every field verbatim into centralized log storage!
    log_line = json.dumps({"event": "boot.config", **raw_config})
    if "sk_live_SUPER_SECRET_9999" in log_line:
        raise AssertionError(
            "Secret leaked to logs! signing_secret appeared verbatim in "
            "structured log output."
        )
