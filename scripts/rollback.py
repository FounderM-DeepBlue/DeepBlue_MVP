#!/usr/bin/env python3
"""
Automated rollback system for releases.
"""
import argparse
import subprocess
import sys
from datetime import datetime


def get_release_tags() -> list:
    """Get all release tags sorted by date."""
    result = subprocess.run(
        ["git", "tag", "--list", "v*", "--sort=-creatordate"],
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.strip().split("\n")


def create_rollback_checkpoint(current_version: str):
    """Create a rollback point before applying update."""
    tag_name = f"rollback-{current_version}-{datetime.now().strftime('%Y%m%d-%H%M%S')}"

    subprocess.run(
        [
            "git",
            "tag",
            "-a",
            tag_name,
            "-m",
            f"Rollback checkpoint for v{current_version}",
        ],
        check=True,
    )
    subprocess.run(["git", "push", "origin", tag_name], check=True)

    print(f"[OK] Rollback checkpoint created: {tag_name}")
    return tag_name


def rollback_to_version(target_version: str):
    """Rollback to a specific version."""
    print(f"Rolling back to version {target_version}...")

    # Verify tag exists
    result = subprocess.run(
        ["git", "tag", "--list", f"v{target_version}"],
        capture_output=True,
        text=True,
        check=True,
    )

    if not result.stdout.strip():
        print(f"[ERROR] Version v{target_version} not found")
        sys.exit(1)

    # Get the commit hash
    commit_hash = subprocess.run(
        ["git", "rev-list", "-n", "1", f"v{target_version}"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()

    print(f"Found commit: {commit_hash[:8]}")

    # Create rollback branch
    branch_name = f"rollback/{target_version}-{datetime.now().strftime('%Y%m%d')}"
    subprocess.run(["git", "checkout", "-b", branch_name, commit_hash], check=True)

    # Tag as emergency release
    emergency_tag = f"v{target_version}-rollback-{datetime.now().strftime('%Y%m%d')}"
    subprocess.run(
        [
            "git",
            "tag",
            "-a",
            emergency_tag,
            "-m",
            f"Emergency rollback to v{target_version}",
        ],
        check=True,
    )

    print(f"[OK] Rollback branch created: {branch_name}")
    print(f"[OK] Emergency tag created: {emergency_tag}")
    print("\nTo complete rollback:")
    print(f"  git push origin {branch_name} {emergency_tag}")
    print(f"  gh release create {emergency_tag} --notes 'Emergency rollback'")


def list_available_rollbacks():
    """List available rollback points."""
    tags = get_release_tags()
    rollback_tags = [t for t in tags if "rollback" in t]

    print("Available rollback points:")
    print("=" * 50)

    for i, tag in enumerate(rollback_tags[:10], 1):  # Show last 10
        # Get commit message
        msg = subprocess.run(
            ["git", "log", "-1", "--pretty=format:%s", tag],
            capture_output=True,
            text=True,
            check=False,
        ).stdout

        # Get date
        date = subprocess.run(
            ["git", "log", "-1", "--pretty=format:%ci", tag],
            capture_output=True,
            text=True,
            check=False,
        ).stdout

        print(f"{i}. {tag}")
        print(f"   Date: {date}")
        print(f"   Message: {msg}\n")


def main():
    parser = argparse.ArgumentParser(description="Manage rollbacks")
    subparsers = parser.add_subparsers(dest="command", help="Commands")

    # Create command
    create_parser = subparsers.add_parser("create", help="Create rollback checkpoint")
    create_parser.add_argument("--version", required=True, help="Current version")

    # Rollback command
    rollback_parser = subparsers.add_parser("rollback", help="Rollback to version")
    rollback_parser.add_argument("--version", required=True, help="Target version")

    # List command
    subparsers.add_parser("list", help="List available rollbacks")

    args = parser.parse_args()

    if args.command == "create":
        create_rollback_checkpoint(args.version)
    elif args.command == "rollback":
        rollback_to_version(args.version)
    elif args.command == "list":
        list_available_rollbacks()
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
