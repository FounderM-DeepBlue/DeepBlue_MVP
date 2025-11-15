#!/usr/bin/env python3
"""
Compare mypy output to baseline, only failing on new errors.
"""

import subprocess
import sys
from pathlib import Path
from typing import Set


BASELINE_FILE = Path("reports/mypy_baseline.txt")


def get_mypy_errors() -> Set[str]:
    """Run mypy and return the set of error lines."""
    result = subprocess.run(
        [sys.executable, "-m", "mypy", "src/", "--strict", "--ignore-missing-imports"],
        capture_output=True,
        text=True,
    )

    errors = set()
    for line in result.stdout.splitlines():
        stripped = line.strip()
        if stripped and not stripped.startswith("Found ") and not stripped.startswith("Success"):
            errors.add(stripped)

    return errors


def compare_to_baseline(current_errors: Set[str]) -> bool:
    """Compare current errors to existing baseline."""
    if not BASELINE_FILE.exists():
        print(f"Creating new baseline at {BASELINE_FILE}")
        BASELINE_FILE.write_text("\n".join(sorted(current_errors)), encoding="utf-8")
        print(f"Baseline created with {len(current_errors)} errors")
        return True

    baseline_errors = set(BASELINE_FILE.read_text(encoding="utf-8").splitlines())

    new_errors = current_errors - baseline_errors
    fixed_errors = baseline_errors - current_errors

    if fixed_errors:
        print(f"{len(fixed_errors)} errors have been fixed! Update baseline?")
        for error in sorted(fixed_errors):
            print(f"  FIXED: {error}")

    if new_errors:
        print(f"{len(new_errors)} NEW mypy errors found:")
        for error in sorted(new_errors):
            print(f"  NEW: {error}")
        return False

    if current_errors:
        print(f"No new mypy errors ({len(current_errors)} existing errors in baseline)")
    else:
        print("All mypy errors resolved!")
        BASELINE_FILE.unlink()

    return True


def main():
    print("Comparing mypy output to baseline...")

    current_errors = get_mypy_errors()
    success = compare_to_baseline(current_errors)

    if not success:
        print("\nTo update baseline after fixing issues:")
        print("  mypy src/ --strict --ignore-missing-imports > reports/mypy_baseline.txt 2>&1")
        sys.exit(1)

    sys.exit(0)


if __name__ == "__main__":
    main()

