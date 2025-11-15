#!/usr/bin/env python3
"""
Compare mypy output to baseline, only fail on NEW errors.

Normalizes paths to work across Windows/Linux.
"""

import subprocess
import sys
from pathlib import Path
from typing import Set

BASELINE_FILE = Path("reports/mypy_baseline.txt")
MYPY_COMMAND = [
    sys.executable,
    "-m",
    "mypy",
    "src/",
    "--strict",
    "--ignore-missing-imports",
]


def normalize_error(error_line: str) -> str:
    """
    Normalize error line for cross-platform comparison.
    - Converts Windows paths (src\\) to Unix paths (src/)
    - Removes Python version-specific details
    - Standardizes whitespace
    """
    normalized = error_line.replace("\\", "/")

    if "hostedtoolcache/Python/" in normalized:
        normalized = normalized.split("/mypy", 1)[-1]
        normalized = "mypy" + normalized

    normalized = normalized.strip()

    if normalized.startswith("note:"):
        normalized = normalized.replace("\\n", "\n")

    return normalized


def run_mypy() -> tuple[int, Set[str]]:
    """Run mypy and return (exit_code, set_of_error_lines)."""
    print("Running mypy...")
    result = subprocess.run(
        MYPY_COMMAND,
        capture_output=True,
        text=True,
    )

    errors: Set[str] = set()
    for line in result.stdout.splitlines():
        normalized = normalize_error(line)
        if (
            normalized
            and not normalized.startswith("Found ")
            and not normalized.startswith("Success")
        ):
            if not ("hostedtoolcache" in normalized and "mypy" in normalized):
                errors.add(normalized)

    return result.returncode, errors


def load_baseline() -> Set[str]:
    """Load and normalize baseline errors."""
    if not BASELINE_FILE.exists():
        return set()

    baseline_errors = set()
    for line in BASELINE_FILE.read_text().splitlines():
        normalized = normalize_error(line)
        if normalized:
            baseline_errors.add(normalized)

    return baseline_errors


def compare_to_baseline(current_errors: Set[str]) -> bool:
    """Compare current errors to baseline."""
    baseline_errors = load_baseline()

    if not baseline_errors:
        print("No baseline found, creating it...")
        BASELINE_FILE.parent.mkdir(parents=True, exist_ok=True)
        BASELINE_FILE.write_text("\n".join(sorted(current_errors)))
        print(f"Baseline created with {len(current_errors)} errors")
        return True

    new_errors = current_errors - baseline_errors
    fixed_errors = baseline_errors - current_errors

    if fixed_errors:
        print(f"{len(fixed_errors)} errors FIXED (great job!):")
        for error in sorted(fixed_errors):
            print(f"  FIXED: {error}")

    if new_errors:
        print(f"{len(new_errors)} NEW mypy errors found:")
        for error in sorted(new_errors):
            print(f"  NEW: {error}")
        return False

    if current_errors:
        print(
            f"No new mypy errors ({len(current_errors)} existing errors match baseline)"
        )
    else:
        print("All mypy errors resolved!")

    return True


def main():
    """Compare mypy output to baseline."""
    print("Comparing mypy output (normalized) to baseline...")

    Path("reports").mkdir(parents=True, exist_ok=True)

    exit_code, current_errors = run_mypy()

    if exit_code > 1:
        print(f"mypy failed to run (exit code {exit_code})")
        sys.exit(1)

    success = compare_to_baseline(current_errors)

    if not success:
        print("\nTo update baseline after intentional fixes:")
        print(f"  {' '.join(MYPY_COMMAND)} > reports/mypy_baseline.txt 2>&1")
        print("\nTo view current baseline content:")
        print("  cat reports/mypy_baseline.txt")
        sys.exit(1)

    sys.exit(0)


if __name__ == "__main__":
    main()
