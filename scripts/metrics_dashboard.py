#!/usr/bin/env python3
"""
Release metrics dashboard generator.
"""
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path


def collect_metrics():
    """Collect release pipeline metrics."""
    metrics = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "dependency_metrics": {},
        "release_metrics": {},
        "architecture_metrics": {},
        "security_metrics": {},
    }

    # Dependency freshness
    try:
        result = subprocess.run(
            ["pip", "list", "--outdated", "--format=json"],
            capture_output=True,
            text=True,
            check=False,
        )
        outdated = json.loads(result.stdout)
        metrics["dependency_metrics"]["outdated_count"] = len(outdated)
        metrics["dependency_metrics"]["outdated_packages"] = [
            pkg["name"] for pkg in outdated[:5]  # Top 5
        ]
    except Exception as e:
        metrics["dependency_metrics"]["error"] = str(e)

    # Release frequency
    try:
        result = subprocess.run(
            ["git", "tag", "--list", "v*", "--sort=-creatordate"],
            capture_output=True,
            text=True,
            check=True,
        )
        tags = result.stdout.strip().split("\n")[:10]
        metrics["release_metrics"]["recent_releases"] = len(tags)

        if len(tags) >= 2:
            # Get dates of last two releases
            dates = []
            for tag in tags[:2]:
                date_result = subprocess.run(
                    ["git", "log", "-1", "--pretty=format:%ci", tag],
                    capture_output=True,
                    text=True,
                    check=True,
                )
                dates.append(datetime.fromisoformat(date_result.stdout.strip()))

            days_between = (dates[0] - dates[1]).days
            metrics["release_metrics"]["days_between_releases"] = days_between
    except Exception as e:
        metrics["release_metrics"]["error"] = str(e)

    # Architecture violations
    try:
        result = subprocess.run(
            ["python", "scripts/validate_architecture.py"],
            capture_output=True,
            text=True,
            check=False,
        )
        metrics["architecture_metrics"]["violations"] = result.returncode != 0
        metrics["architecture_metrics"]["output"] = result.stdout
    except Exception as e:
        metrics["architecture_metrics"]["error"] = str(e)

    # Security audit summary
    audit_path = Path("audit-report.json")
    if audit_path.exists():
        try:
            audit_data = json.loads(audit_path.read_text())
            metrics["security_metrics"]["vulnerabilities"] = len(
                audit_data.get("vulnerabilities", [])
            )
        except Exception:
            metrics["security_metrics"]["vulnerabilities"] = "parse_error"
    else:
        metrics["security_metrics"]["vulnerabilities"] = "no_audit"

    return metrics


def generate_dashboard():
    """Generate HTML dashboard."""
    metrics = collect_metrics()

    html_template = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>StockAnalyzer - Release Metrics Dashboard</title>
        <style>
            body { font-family: Arial, sans-serif; margin: 40px; background: #f5f5f5; }
            .metric { background: white; padding: 20px; margin: 10px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
            .metric h2 { margin-top: 0; color: #333; }
            .good { border-left: 5px solid #4CAF50; }
            .warning { border-left: 5px solid #FF9800; }
            .error { border-left: 5px solid #F44336; }
            .value { font-size: 2em; font-weight: bold; color: #2196F3; }
        </style>
    </head>
    <body>
        <h1>🚀 StockAnalyzer Release Metrics</h1>
        <p>Generated: {{timestamp}}</p>

        <div class="metric {{dependency_health}}">
            <h2>📦 Dependencies</h2>
            <div class="value">{{outdated_count}}</div>
            <p>Outdated packages</p>
            <details>
                <summary>Top outdated packages</summary>
                <ul>{{outdated_list}}</ul>
            </details>
        </div>

        <div class="metric {{release_health}}">
            <h2>🎯 Release Frequency</h2>
            <div class="value">{{release_count}}</div>
            <p>Recent releases</p>
            <p>{{release_frequency}}</p>
        </div>

        <div class="metric {{architecture_health}}">
            <h2>🏗️ Architecture</h2>
            <p>{{architecture_status}}</p>
        </div>

        <div class="metric {{security_health}}">
            <h2>🔒 Security</h2>
            <div class="value">{{vuln_count}}</div>
            <p>Vulnerabilities</p>
        </div>
    </body>
    </html>
    """

    # Determine health statuses
    deps = metrics["dependency_metrics"]
    releases = metrics["release_metrics"]
    arch = metrics["architecture_metrics"]
    sec = metrics["security_metrics"]

    context = {
        "timestamp": metrics["timestamp"],
        "outdated_count": deps.get("outdated_count", "N/A"),
        "outdated_list": "".join(
            f"<li>{p}</li>" for p in deps.get("outdated_packages", [])
        ),
        "dependency_health": "error"
        if deps.get("outdated_count", 0) > 5
        else "warning"
        if deps.get("outdated_count", 0) > 0
        else "good",
        "release_count": releases.get("recent_releases", "N/A"),
        "release_frequency": f"~{releases.get('days_between_releases', 'N/A')} days between releases",
        "release_health": "good",
        "architecture_status": "✅ No violations"
        if not arch.get("violations")
        else "❌ Violations detected",
        "architecture_health": "error" if arch.get("violations") else "good",
        "vuln_count": sec.get("vulnerabilities", "N/A"),
        "security_health": "error"
        if sec.get("vulnerabilities") not in [0, "no_audit"]
        else "good",
    }

    dashboard = (
        html_template.replace("{{timestamp}}", context["timestamp"])
        .replace("{{outdated_count}}", str(context["outdated_count"]))
        .replace("{{outdated_list}}", context["outdated_list"])
        .replace("{{dependency_health}}", context["dependency_health"])
        .replace("{{release_count}}", str(context["release_count"]))
        .replace("{{release_frequency}}", context["release_frequency"])
        .replace("{{release_health}}", context["release_health"])
        .replace("{{architecture_status}}", context["architecture_status"])
        .replace("{{architecture_health}}", context["architecture_health"])
        .replace("{{vuln_count}}", str(context["vuln_count"]))
        .replace("{{security_health}}", context["security_health"])
    )

    Path("metrics-dashboard.html").write_text(dashboard, encoding="utf-8")
    print("[OK] Metrics dashboard generated: metrics-dashboard.html")

    # Also save raw JSON
    Path("metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")


if __name__ == "__main__":
    generate_dashboard()
