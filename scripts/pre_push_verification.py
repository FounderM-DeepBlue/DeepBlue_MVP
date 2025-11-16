#!/usr/bin/env python3
"""
Pre-push verification script that runs all guardrails.
"""

import os
import subprocess
import sys
from pathlib import Path


def run_command(name, cmd, cwd=None, env=None):
    """Run a command and report results."""
    print(f"\n{'='*60}")
    print(f"Running: {name}")
    print(f"Command: {' '.join(cmd)}")
    print(f"{'='*60}\n")

    try:
        subprocess.run(cmd, cwd=cwd, env=env, check=True)
        print(f"[OK] {name} PASSED")
        return True
    except subprocess.CalledProcessError as e:
        print(f"[ERROR] {name} FAILED")
        print(f"Exit code: {e.returncode}")
        return False
    except FileNotFoundError:
        print(f"[WARN] {name} SKIPPED (tool not installed)")
        return False


def main():
    """Run all pre-push guardrails."""
    print("PRE-PUSH GUARDRAIL VERIFICATION")
    print("This will take 2-3 minutes...\n")

    project_root = Path(__file__).parent.parent

    required_files = [
        ".pre-commit-config.yaml",
        "pyproject.toml",
        "requirements.txt",
        "requirements-dev.txt",
        ".github/workflows/ci.yml",
    ]

    print("[INFO] Checking configuration files...")
    missing_files = [f for f in required_files if not (project_root / f).exists()]
    if missing_files:
        print(f"[ERROR] Missing files: {missing_files}")
        sys.exit(1)
    else:
        print("[OK] All configuration files present\n")

    success = True
    env = os.environ.copy()
    env["SKIP"] = "end-of-file-fixer,test-coverage"
    success &= run_command(
        "Pre-commit hooks",
        ["python", "-m", "pre_commit", "run", "--all-files"],
        cwd=project_root,
        env=env,
    )
    success &= run_command(
        "Security scan",
        ["python", "scripts/security_scan.py"],
        cwd=project_root,
    )
    success &= run_command(
        "Architecture validation",
        ["python", "scripts/validate_architecture.py"],
        cwd=project_root,
    )
    success &= run_command(
        "Type checking",
        [
            "python",
            "-m",
            "mypy",
            "--python-version",
            "3.11",
            "--config-file",
            "pyproject.toml",
            "src/",
        ],
        cwd=project_root,
    )
    success &= run_command(
        "Test suite with coverage",
        [
            "python",
            "-m",
            "pytest",
            "--cov=src",
            "--cov-fail-under=90",
            "--cov-report=html",
            "tests/",
        ],
        cwd=project_root,
    )
    success &= run_command(
        "Technical debt analysis",
        ["python", "scripts/measure_tech_debt.py"],
        cwd=project_root,
    )

    print(f"\n{'='*60}")
    print("VERIFICATION SUMMARY")
    print(f"{'='*60}")
    if success:
        print("[OK] ALL GUARDRAILS PASSED")
        print("[OK] Safe to push!")
        sys.exit(0)
    print("[ERROR] SOME GUARDRAILS FAILED")
    print("[ERROR] Fix issues before pushing")
    sys.exit(1)


if __name__ == "__main__":
    main()
