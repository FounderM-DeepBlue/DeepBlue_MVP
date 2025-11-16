#!/usr/bin/env python3
"""
Automated version bumping with changelog generation.
"""
import argparse
import subprocess
import sys
from datetime import datetime
from pathlib import Path


def generate_changelog(version_type: str):
    """Auto-generate changelog from commits."""
    # Get commits since last tag
    result = subprocess.run(
        [
            "git",
            "log",
            "--pretty=format:%s",
            "v$(git describe --tags --abbrev=0)..HEAD",
        ],
        capture_output=True,
        text=True,
        check=False,
    )

    if result.returncode != 0:
        print("Warning: Could not get commits, starting fresh")
        commits = []
    else:
        commits = result.stdout.strip().split("\n")

    # Categorize commits
    features = [c for c in commits if c.startswith("feat:")]
    fixes = [c for c in commits if c.startswith("fix:")]
    deps = [c for c in commits if c.startswith("deps:")]

    # Read existing changelog
    changelog_path = Path("CHANGELOG.md")
    if changelog_path.exists():
        existing_content = changelog_path.read_text()
    else:
        existing_content = "# Changelog\n\nAll notable changes to this project.\n\n"

    # Generate new section
    new_section = f"\n## [{version_type}] - {datetime.now().strftime('%Y-%m-%d')}\n\n"

    if features:
        new_section += (
            "### Features\n" + "\n".join(f"- {f[5:]}" for f in features) + "\n\n"
        )

    if fixes:
        new_section += (
            "### Bug Fixes\n" + "\n".join(f"- {f[4:]}" for f in fixes) + "\n\n"
        )

    if deps:
        new_section += (
            "### Dependencies\n" + "\n".join(f"- {d[5:]}" for d in deps) + "\n\n"
        )

    # Write updated changelog
    parts = existing_content.split("\n", 3)
    if len(parts) > 2:
        updated = f"{parts[0]}\n\n{new_section}\n{parts[3]}"
    else:
        updated = f"{existing_content}\n{new_section}"

    changelog_path.write_text(updated)
    print(f"✅ Updated CHANGELOG.md with {len(features)} features, {len(fixes)} fixes")


def main():
    parser = argparse.ArgumentParser(description="Bump version and generate changelog")
    parser.add_argument(
        "part", choices=["major", "minor", "patch"], help="Version part to bump"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be done without doing it",
    )

    args = parser.parse_args()

    if args.dry_run:
        print(f"Would bump {args.part} version and update changelog")
        return

    try:
        # Generate changelog
        generate_changelog(args.part)

        # Bump version
        subprocess.run(["bump-my-version", "bump", args.part], check=True)

        print(f"✅ Successfully bumped {args.part} version")

    except subprocess.CalledProcessError as e:
        print(f"❌ Error during version bump: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
