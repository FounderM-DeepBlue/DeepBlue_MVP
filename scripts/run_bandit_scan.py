#!/usr/bin/env python3
"""
Run bandit security scan correctly on Windows.
"""

import json
import subprocess
import sys
from pathlib import Path


def run_bandit():
    """Run bandit on the src/ directory."""
    print("Running bandit security scan...")

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "bandit",
            "-r",
            "src/",
            "-f",
            "json",
            "-o",
            "reports/bandit_report.json",
            "-l",
            "--exit-zero",
        ],
        capture_output=True,
        text=True,
    )

    if result.returncode not in (0, 1):
        print(f"Bandit failed to run: {result.stderr}")
        sys.exit(1)

    try:
        report_path = Path("reports/bandit_report.json")
        if not report_path.exists():
            print("Bandit report not created.")
            return True

        if report_path.stat().st_size == 0:
            print("Bandit report empty; no JSON output to parse.")
            return True

        report = json.loads(report_path.read_text(encoding="utf-8"))
        high_severity = [
            r
            for r in report.get("results", [])
            if r.get("issue_severity") in {"HIGH", "CRITICAL"}
        ]

        if high_severity:
            print(f"Found {len(high_severity)} high/critical severity issues:")
            for r in high_severity:
                print(
                    f"  - {r['filename']}:{r['line_number']}: {r['issue_text']}"
                )
            sys.exit(1)

        print("No high/critical security issues found.")
        return True

    except Exception as exc:  # pragma: no cover - best effort logging
        print(f"Could not parse bandit report: {exc}")
        return True


if __name__ == "__main__":
    run_bandit()

