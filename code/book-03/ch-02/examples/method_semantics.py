"""HTTP method safety, idempotency, and automatic retry rules."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class MethodSemantics:
    method: str
    safe: bool
    idempotent: bool
    cacheable: bool

    @property
    def auto_retry_safe(self) -> bool:
        """Network proxies may auto-retry idempotent methods on reset."""
        return self.idempotent


HTTP_METHODS: dict[str, MethodSemantics] = {
    "GET": MethodSemantics("GET", safe=True, idempotent=True, cacheable=True),
    "HEAD": MethodSemantics(
        "HEAD", safe=True, idempotent=True, cacheable=True
    ),
    "PUT": MethodSemantics(
        "PUT", safe=False, idempotent=True, cacheable=False
    ),
    "DELETE": MethodSemantics(
        "DELETE", safe=False, idempotent=True, cacheable=False
    ),
    "POST": MethodSemantics(
        "POST", safe=False, idempotent=False, cacheable=False
    ),
    "PATCH": MethodSemantics(
        "PATCH", safe=False, idempotent=False, cacheable=False
    ),
}


def can_proxy_auto_retry(method: str) -> bool:
    """Return True only if repeating the call causes no duplicate effect."""
    spec = HTTP_METHODS.get(method.upper())
    if spec is None:
        raise ValueError(f"Unknown HTTP method: {method!r}")
    return spec.auto_retry_safe


if __name__ == "__main__":
    for name, spec in HTTP_METHODS.items():
        print(
            f"{name:<6} | safe={str(spec.safe):<5} "
            f"| idempotent={str(spec.idempotent):<5} "
            f"| auto_retry={spec.auto_retry_safe}"
        )
