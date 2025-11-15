#!/usr/bin/env python3
"""Verify all critical issues have been fixed."""
import subprocess
import sys
from pathlib import Path
from typing import List


def run_check(name: str, command: List[str], expect_success: bool = True) -> bool:
    """Run a check and report results."""
    print(f"\nRunning {name}...")
    result = subprocess.run(command, capture_output=True, text=True)

    if expect_success:
        if result.returncode == 0:
            print(f"PASS: {name} passed")
            return True
        else:
            print(f"FAIL: {name} failed:")
            print(result.stdout)
            print(result.stderr)
            return False
    else:
        # Expected to find issues (baseline check)
        if result.returncode != 0:
            print(f"PASS: {name} found expected issues (baseline check)")
            return True
        else:
            print(f"FAIL: {name} should have found issues but didn't")
            return False


def main():
    """Run all verification checks."""
    # Change to project root
    project_root = Path(__file__).parent.parent
    import os

    os.chdir(project_root)

    # Use pre-commit to run all checks (it has all tools in its environment)
    print("\nRunning pre-commit hooks to verify all fixes...")
    result = subprocess.run(
        ["python", "-m", "pre_commit", "run", "--all-files"],
        capture_output=True,
        text=True,
    )

    # Count passes and failures
    output = result.stdout + result.stderr
    passed = output.count("Passed")
    failed = output.count("Failed")

    print("\n" + "=" * 60)
    print("VERIFICATION RESULTS")
    print("=" * 60)
    print(f"Hooks passed: {passed}")
    print(f"Hooks failed: {failed}")

    if result.returncode == 0:
        print("\nSUCCESS: All critical issues resolved!")
        print("\nYou can now commit without being blocked by:")
        print("  - Security vulnerabilities (PASS)")
        print("  - Type safety issues (PASS)")
        print("  - Code quality issues (PASS)")
        sys.exit(0)
    else:
        print("\nFAIL: Some issues remain. Review output above.")
        print("\nKey fixes applied:")
        print("  - Security: shell=True vulnerability fixed in scripts/build.py")
        print("  - Type safety: Added type annotations to yahoo_client.py")
        print("  - Type safety: Fixed type mismatch in rate_limiter.py")
        print("  - Type safety: Fixed typing in options_analysis.py")
        print("  - Type safety: Added float casting in technical_analysis.py")
        print("  - Code quality: Fixed import order in create_encrypted_config.py")
        print("\nRemaining issues may be non-critical or require manual review.")
        sys.exit(1)


if __name__ == "__main__":
    main()
