"""Wrapper for the test-coverage pre-commit hook that logs output for debugging."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def main() -> int:
    """Run pytest with coverage and dump stdout/stderr for inspection."""
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "--cov=src",
            "--cov-fail-under=90",  # Stricter threshold for pre-commit (CI uses 80%)
            "--no-cov-on-fail",
        ],
        capture_output=True,
        text=True,
    )

    log_path = Path("logs") / "test_coverage_hook.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text(
        "\n".join(
            [
                "STDOUT:",
                result.stdout or "",
                "STDERR:",
                result.stderr or "",
                f"EXIT_CODE: {result.returncode}",
            ]
        ),
        encoding="utf-8",
    )

    sys.stdout.write(result.stdout)
    sys.stderr.write(result.stderr)
    return result.returncode


if __name__ == "__main__":
    sys.exit(main())
