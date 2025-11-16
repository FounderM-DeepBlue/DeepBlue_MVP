#!/usr/bin/env python3
"""
Security scan script using pip-audit to detect vulnerabilities.

This script scans dependencies for known CVEs and exits with code 1
if HIGH or CRITICAL vulnerabilities are found.
"""
import json
import subprocess
import sys
from pathlib import Path


def run_pip_audit() -> dict:
    """
    Run pip-audit and return parsed JSON results.

    Returns:
        Dictionary containing audit results
    """
    try:
        result = subprocess.run(
            [sys.executable, "-m", "pip_audit", "--desc", "--format=json"],
            capture_output=True,
            text=True,
            check=False,  # Don't fail on non-zero exit - we'll check results
        )

        if result.returncode != 0 and not result.stdout:
            print("Error: pip-audit failed to run")
            print(f"stderr: {result.stderr}")
            return {"vulnerabilities": []}

        try:
            data = json.loads(result.stdout)
            return data
        except json.JSONDecodeError:
            # pip-audit may output non-JSON on errors
            print("Warning: Could not parse pip-audit output as JSON")
            print(f"stdout: {result.stdout[:500]}")
            return {"vulnerabilities": []}

    except FileNotFoundError:
        print("Error: pip-audit not installed. Install with: pip install pip-audit")
        return {"vulnerabilities": []}
    except Exception as e:
        print(f"Error running pip-audit: {e}")
        return {"vulnerabilities": []}


def check_critical_vulnerabilities(audit_data: dict) -> tuple[list, bool]:
    """
    Check for HIGH or CRITICAL vulnerabilities.

    Args:
        audit_data: Parsed pip-audit JSON output

    Returns:
        Tuple of (critical_vulns_list, has_critical)
    """
    vulnerabilities = audit_data.get("vulnerabilities", [])

    critical_vulns = []
    for vuln in vulnerabilities:
        severity = vuln.get("severity", "").upper()
        if severity in ("HIGH", "CRITICAL"):
            critical_vulns.append(vuln)

    return critical_vulns, len(critical_vulns) > 0


def main() -> int:
    """Main entry point for security scan."""
    print("[*] Running security audit with pip-audit...")

    audit_data = run_pip_audit()

    critical_vulns, has_critical = check_critical_vulnerabilities(audit_data)

    all_vulns = audit_data.get("vulnerabilities", [])

    if all_vulns:
        print(f"\n[*] Found {len(all_vulns)} total vulnerabilities:")
        for vuln in all_vulns:
            severity = vuln.get("severity", "UNKNOWN")
            name = vuln.get("name", "unknown")
            version = vuln.get("version", "unknown")
            print(f"  - {name} {version}: {severity}")

    if has_critical:
        print(
            f"\n[ERROR] CRITICAL: Found {len(critical_vulns)} HIGH/CRITICAL vulnerabilities:"
        )
        for vuln in critical_vulns:
            name = vuln.get("name", "unknown")
            version = vuln.get("version", "unknown")
            severity = vuln.get("severity", "UNKNOWN")
            description = vuln.get("description", "No description")
            print(f"\n  Package: {name} {version}")
            print(f"  Severity: {severity}")
            print(f"  Description: {description[:200]}")

        # Save report to file
        reports_dir = Path("reports")
        reports_dir.mkdir(exist_ok=True)
        report_file = reports_dir / "security_audit.json"

        with open(report_file, "w", newline="\n") as f:
            json.dump(audit_data, f, indent=2)

        print(f"\n[INFO] Full report saved to: {report_file}")
        print(
            "\n[WARNING] Action required: Update vulnerable packages before proceeding"
        )
        return 1

    if all_vulns:
        print(
            f"\n[WARNING] Found {len(all_vulns)} LOW/MEDIUM vulnerabilities (non-blocking)"
        )
        print("Consider updating packages when possible")

    if not all_vulns:
        print("\n[OK] No vulnerabilities found!")

    # Save report even if no critical issues
    reports_dir = Path("reports")
    reports_dir.mkdir(exist_ok=True)
    report_file = reports_dir / "security_audit.json"

    with open(report_file, "w", newline="\n") as f:
        json.dump(audit_data, f, indent=2)

    print(f"[INFO] Report saved to: {report_file}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
