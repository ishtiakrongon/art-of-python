"""Milestone 1: 12-factor typed configuration with secret redaction."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

VALID_LOG_LEVELS = frozenset({"DEBUG", "INFO", "WARNING", "ERROR"})


@dataclass(frozen=True)
class AppConfig:
    """Validated, immutable runtime configuration with redacted repr."""

    env: str
    db_path: str
    cache_max_size: int
    cache_ttl_s: float
    log_level: str
    signing_secret: str = field(repr=False)

    def safe_dict(self) -> dict[str, object]:
        """Return a log-safe dictionary with secrets masked."""
        return {
            "env": self.env,
            "db_path": self.db_path,
            "cache_max_size": self.cache_max_size,
            "cache_ttl_s": self.cache_ttl_s,
            "log_level": self.log_level,
            "signing_secret": "***REDACTED***",
        }

    def __repr__(self) -> str:
        return (
            f"AppConfig(env={self.env!r}, db_path={self.db_path!r}, "
            f"cache_max_size={self.cache_max_size}, "
            f"cache_ttl_s={self.cache_ttl_s}, "
            f"log_level={self.log_level!r}, "
            "signing_secret='***REDACTED***')"
        )

    @classmethod
    def from_env(cls, environ: Mapping[str, str]) -> AppConfig:
        env = environ.get("OPS_ENV", "development").strip().lower()
        if env not in {"development", "staging", "production"}:
            raise ValueError(f"Invalid OPS_ENV: '{env}'.")

        secret = environ.get("OPS_SIGNING_SECRET", "")
        if len(secret) < 16:
            raise ValueError(
                "OPS_SIGNING_SECRET must be at least 16 characters."
            )

        cache_max = int(environ.get("OPS_CACHE_MAX_SIZE", "64"))
        cache_ttl = float(environ.get("OPS_CACHE_TTL_S", "30.0"))
        if cache_max < 1 or cache_ttl <= 0:
            raise ValueError("Cache size and TTL must be positive.")

        log_level = environ.get("OPS_LOG_LEVEL", "INFO").strip().upper()
        if log_level not in VALID_LOG_LEVELS:
            raise ValueError(f"Invalid OPS_LOG_LEVEL: '{log_level}'.")

        return cls(
            env=env,
            db_path=environ.get("OPS_DB_PATH", ":memory:"),
            cache_max_size=cache_max,
            cache_ttl_s=cache_ttl,
            log_level=log_level,
            signing_secret=secret,
        )


if __name__ == "__main__":
    cfg = AppConfig.from_env(
        {
            "OPS_ENV": "staging",
            "OPS_SIGNING_SECRET": "staging-secret-key-2026",
        }
    )
    print(cfg)
    print("Safe dict:", cfg.safe_dict())
