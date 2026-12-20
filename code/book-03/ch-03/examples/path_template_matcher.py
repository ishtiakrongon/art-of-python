"""Compile parameterized URL templates like /rooms/{room_id} into regex."""

from __future__ import annotations

import re

PARAM_RE = re.compile(r"\{([a-zA-Z_][a-zA-Z0-9_]*)\}")


def compile_path_template(template: str) -> re.Pattern[str]:
    """Turn '/rooms/{room_id}' into an anchored named-group regex."""
    if not template.startswith("/"):
        raise ValueError("Route template must start with '/'.")
    parts: list[str] = []
    pos = 0
    for match in PARAM_RE.finditer(template):
        parts.append(re.escape(template[pos : match.start()]))
        name = match.group(1)
        parts.append(f"(?P<{name}>[^/]+)")
        pos = match.end()
    parts.append(re.escape(template[pos:]))
    return re.compile("^" + "".join(parts) + "$")


def match_template(template: str, path: str) -> dict[str, str] | None:
    """Return extracted path parameters if path matches, else None."""
    matched = compile_path_template(template).match(path)
    return matched.groupdict() if matched else None


if __name__ == "__main__":
    tmpl = "/rooms/{room_id}/bookings/{booking_id}"
    print("Match :", match_template(tmpl, "/rooms/402/bookings/bk-99"))
    print("Miss  :", match_template(tmpl, "/rooms/402/payments/99"))
