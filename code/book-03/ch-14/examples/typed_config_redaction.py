"""12-factor typed configuration with boot-time validation and redaction."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field


@dataclass(frozen=True)
class ServiceConfig:
    """Immutable 12-factor configuration parsed from environment variables."""

    env: str
    db_path: str
    cache_max_entries: int
    cache_ttl_s: float
    signing_secret: str = field(repr=False)

    def __repr__(self) -> str:
        return (
            f"ServiceConfig(env={self.env!r}, db_path={self.db_path!r}, "
            f"cache_max_entries={self.cache_max_entries}, "
            f"cache_ttl_s={self.cache_ttl_s}, "
            "signing_secret='***REDACTED***')"
        )

    @classmethod
    def from_env(cls, environ: Mapping[str, str]) -> ServiceConfig:
        env = environ.get("APP_ENV", "development").strip().lower()
        if env not in {"development", "staging", "production"}:
            raise ValueError(f"Unsupported APP_ENV: '{env}'.")

        secret = environ.get("APP_SIGNING_SECRET", "")
        if len(secret) < 16:
            raise ValueError(
                "APP_SIGNING_SECRET must be at least 16 characters."
            )

        max_entries = int(environ.get("APP_CACHE_MAX_ENTRIES", "128"))
        ttl_s = float(environ.get("APP_CACHE_TTL_S", "60.0"))
        if max_entries < 1 or ttl_s <= 0:
            raise ValueError("Cache size and TTL must be positive.")

        return cls(
            env=env,
            db_path=environ.get("APP_DB_PATH", ":memory:"),
            cache_max_entries=max_entries,
            cache_ttl_s=ttl_s,
            signing_secret=secret,
        )


if __name__ == "__main__":
    cfg = ServiceConfig.from_env(
        {
            "APP_ENV": "production",
            "APP_SIGNING_SECRET": "ultra-secret-hotel-key-2026",
            "APP_CACHE_MAX_ENTRIES": "256",
        }
    )
    print(repr(cfg))
