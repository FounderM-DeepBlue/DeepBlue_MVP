#!/usr/bin/env python3
"""
Compare mypy output to baseline, only fail on NEW errors.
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
        stripped = line.strip()
        if (
            stripped
            and not stripped.startswith("Found ")
            and not stripped.startswith("Success")
        ):
            errors.add(stripped)

    return result.returncode, errors


def compare_to_baseline(current_errors: Set[str]) -> bool:
    """Compare current errors to the existing baseline."""
    if not BASELINE_FILE.exists():
        print(f"Baseline file missing, creating at {BASELINE_FILE}")
        BASELINE_FILE.parent.mkdir(parents=True, exist_ok=True)
        BASELINE_FILE.write_text("\n".join(sorted(current_errors)), encoding="utf-8")
        print(f"Baseline created with {len(current_errors)} errors")
        return True

    baseline_errors = set(BASELINE_FILE.read_text(encoding="utf-8").splitlines())

    new_errors = current_errors - baseline_errors
    fixed_errors = baseline_errors - current_errors

    if fixed_errors:
        print(f"{len(fixed_errors)} errors FIXED (update baseline if needed):")
        for error in sorted(fixed_errors):
            print(f"  FIXED: {error}")

    if new_errors:
        print(f"{len(new_errors)} NEW mypy errors found:")
        for error in sorted(new_errors):
            print(f"  NEW: {error}")
        print(f"\nBaseline currently has {len(baseline_errors)} errors")
        return False

    if current_errors:
        print(f"No new mypy errors ({len(current_errors)} existing errors in baseline)")
    else:
        print("All mypy errors resolved!")

    return True


def main():
    """Compare mypy output to baseline."""
    print("Comparing mypy output to baseline...")

    Path("reports").mkdir(parents=True, exist_ok=True)
    exit_code, current_errors = run_mypy()

    if exit_code > 1:
        print(f"mypy failed to run (exit code {exit_code})")
        sys.exit(exit_code)

    success = compare_to_baseline(current_errors)

    if not success:
        print("\nTo update baseline after fixing issues:")
        print(f"  {' '.join(MYPY_COMMAND)} > reports/mypy_baseline.txt 2>&1")
        sys.exit(1)

    sys.exit(0)


if __name__ == "__main__":
    main()
