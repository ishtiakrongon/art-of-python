"""12-factor typed configuration for the Hotel Room Operations Service."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field


@dataclass(frozen=True)
class OpsConfig:
    """Immutable runtime settings with automatic signing-secret redaction."""

    env: str = "development"
    db_path: str = ":memory:"
    signing_secret: str = field(
        default="dev-hotel-ops-signing-secret-32b", repr=False
    )
    token_ttl_s: int = 900
    cache_max_size: int = 128
    cache_ttl_s: float = 30.0
    rate_limit_capacity: int = 20
    rate_limit_refill_per_s: float = 5.0

    def __post_init__(self) -> None:
        if self.env not in {"development", "staging", "production"}:
            raise ValueError(f"Unsupported env: '{self.env}'.")
        if len(self.signing_secret) < 16:
            raise ValueError("signing_secret must be at least 16 characters.")
        if self.token_ttl_s <= 0:
            raise ValueError("token_ttl_s must be positive.")
        if self.cache_max_size < 1 or self.cache_ttl_s <= 0:
            raise ValueError("Cache bounds must be positive.")
        if self.rate_limit_capacity < 1 or self.rate_limit_refill_per_s <= 0:
            raise ValueError("Rate-limit parameters must be positive.")

    def safe_dict(self) -> dict[str, object]:
        return {
            "env": self.env,
            "db_path": self.db_path,
            "signing_secret": "***REDACTED***",
            "token_ttl_s": self.token_ttl_s,
            "cache_max_size": self.cache_max_size,
            "cache_ttl_s": self.cache_ttl_s,
            "rate_limit_capacity": self.rate_limit_capacity,
            "rate_limit_refill_per_s": self.rate_limit_refill_per_s,
        }

    def __repr__(self) -> str:
        return (
            f"OpsConfig(env={self.env!r}, db_path={self.db_path!r}, "
            "signing_secret='***REDACTED***', "
            f"token_ttl_s={self.token_ttl_s}, "
            f"cache_max_size={self.cache_max_size}, "
            f"cache_ttl_s={self.cache_ttl_s}, "
            f"rate_limit_capacity={self.rate_limit_capacity}, "
            f"rate_limit_refill_per_s={self.rate_limit_refill_per_s})"
        )

    @classmethod
    def from_env(cls, environ: Mapping[str, str]) -> OpsConfig:
        return cls(
            env=environ.get("OPS_ENV", "development").strip().lower(),
            db_path=environ.get("OPS_DB_PATH", ":memory:"),
            signing_secret=environ.get(
                "OPS_SIGNING_SECRET", "dev-hotel-ops-signing-secret-32b"
            ),
            token_ttl_s=int(environ.get("OPS_TOKEN_TTL_S", "900")),
            cache_max_size=int(environ.get("OPS_CACHE_MAX_SIZE", "128")),
            cache_ttl_s=float(environ.get("OPS_CACHE_TTL_S", "30.0")),
            rate_limit_capacity=int(environ.get("OPS_RATE_CAPACITY", "20")),
            rate_limit_refill_per_s=float(
                environ.get("OPS_RATE_REFILL", "5")
            ),
        )
