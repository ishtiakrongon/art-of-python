"""Unified verification script for The Art of Python learning library.

Checks:
1. Every <CodeFile src="..." /> in MDX manuscripts points to a real file.
2. Ruff lint and formatting pass across code/ and scripts/.
3. Pyright static type checking passes across passing examples and projects.
4. Pytest passes across all chapter test suites.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT_DIR = ROOT / "site" / "src" / "content"
CODE_DIR = ROOT / "code"

CODE_FILE_RE = re.compile(r'<CodeFile\b[^>]*\bsrc=["\']([^"\']+)["\']')


def run_step(
    label: str, cmd: list[str], extra_env: dict[str, str] | None = None
) -> bool:
    print(f"\n==> {label}")
    print(f"    $ {' '.join(cmd)}")
    env = {**os.environ, **extra_env} if extra_env else None
    result = subprocess.run(cmd, cwd=ROOT, env=env)
    if result.returncode != 0:
        print(f"[FAIL] {label} exited with code {result.returncode}")
        return False
    print(f"[PASS] {label}")
    return True


def check_code_imports() -> bool:
    print("\n==> Checking <CodeFile> source references in manuscripts")
    if not CONTENT_DIR.exists():
        print(f"[FAIL] Content directory missing: {CONTENT_DIR}")
        return False

    missing: list[tuple[Path, str]] = []
    checked = 0

    for mdx_file in sorted(CONTENT_DIR.rglob("*.mdx")):
        text = mdx_file.read_text(encoding="utf-8")
        for match in CODE_FILE_RE.finditer(text):
            rel_src = match.group(1)
            target = CODE_DIR / rel_src
            checked += 1
            if not target.is_file():
                missing.append((mdx_file.relative_to(ROOT), rel_src))

    if missing:
        for doc_path, rel_src in missing:
            print(f"[FAIL] {doc_path}: missing code file 'code/{rel_src}'")
        return False

    print(f"[PASS] Verified {checked} <CodeFile> reference(s) exist.")
    return True


def main() -> int:
    steps_ok = True
    steps_ok &= check_code_imports()
    steps_ok &= run_step(
        "Ruff lint", ["uv", "run", "ruff", "check", "code", "scripts"]
    )
    steps_ok &= run_step(
        "Ruff format check",
        ["uv", "run", "ruff", "format", "--check", "code", "scripts"],
    )
    steps_ok &= run_step("Pyright type check", ["uv", "run", "pyright"])
    steps_ok &= run_step(
        "Pytest test suite",
        ["uv", "run", "pytest"],
        extra_env={"PYTHONHASHSEED": "0"},
    )

    if not steps_ok:
        print(
            "\nVerification FAILED. Fix the issues above before publishing."
        )
        return 1

    print("\nAll Python & manuscript integrity checks PASSED.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
