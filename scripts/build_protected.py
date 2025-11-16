#!/usr/bin/env python3
"""
Protected desktop build script for Stock/Crypto Analyzer.

Responsibilities:
- Resolve and install the correct requirements file.
- Run configuration encryption script.
- Invoke PyInstaller in onefile mode using main.py in project root.
- Support production vs. non-production builds.
- Be safe on Windows consoles (no Unicode emojis in stdout).
"""

from __future__ import annotations

import argparse
import platform
import subprocess
import sys
from pathlib import Path
from typing import Optional

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ENTRY = REPO_ROOT / "main.py"
DEFAULT_OUTPUT_DIR = REPO_ROOT / "dist"
DEFAULT_BUILD_DIR = REPO_ROOT / "build"


def _run(cmd: list[str], dry_run: bool = False) -> None:
    """Run a subprocess command with logging."""
    print("Running:", " ".join(str(c) for c in cmd))
    if dry_run:
        print("Dry-run enabled, command not executed.")
        return
    subprocess.run(cmd, check=True)


def _find_requirements_file(explicit: Optional[str]) -> Path:
    """
    Resolve the requirements file to use.

    Precedence:
    1. Explicit path via --requirements (must exist or error).
    2. Optional platform-specific file: requirements/requirements-{platform}.txt
       where platform ∈ {linux, windows, macos}.
    3. Fallback: requirements.txt in repo root.

    If nothing is found, exit with error.
    """
    if explicit:
        req = Path(explicit)
        if req.is_file():
            print(f"Using explicitly specified requirements file: {req}")
            return req
        print(f"ERROR: Specified requirements file not found: {req}")
        sys.exit(1)

    system = platform.system().lower()
    platform_key = {
        "linux": "linux",
        "windows": "windows",
        "darwin": "macos",
    }.get(system, "generic")

    candidates = [
        REPO_ROOT / "requirements" / f"requirements-{platform_key}.txt",
        REPO_ROOT / "requirements" / "requirements.txt",
        REPO_ROOT / "requirements.txt",
    ]

    print("Searching for requirements file in the following locations:")
    for c in candidates:
        print(f"  - {c}")

    for path in candidates:
        if path.is_file():
            print(f"Found requirements file: {path}")
            return path

    print("ERROR: No suitable requirements file found.")
    print("Looked for OS-specific files and requirements.txt in repo root.")
    sys.exit(1)


def _install_requirements(requirements: Path, dry_run: bool) -> None:
    """Install dependencies from the resolved requirements file."""
    print(f"Installing dependencies from {requirements}")
    cmd = [sys.executable, "-m", "pip", "install", "-r", str(requirements)]
    _run(cmd, dry_run=dry_run)


def _encrypt_configuration(dry_run: bool) -> None:
    """
    Run the config encryption helper script, if present.

    This script is expected to:
    - Create config/encrypted_config.json
    - Handle its own logging.
    """
    script = REPO_ROOT / "scripts" / "create_encrypted_config.py"
    if not script.is_file():
        print(f"No encryption script found at {script}, skipping config encryption.")
        return

    print("Encrypting configuration...")
    cmd = [sys.executable, str(script)]
    try:
        _run(cmd, dry_run=dry_run)
    except subprocess.CalledProcessError as exc:
        print(f"ERROR: Configuration encryption failed: {exc}")
        sys.exit(1)
    print("Configuration encrypted.")


def _build_with_pyinstaller(
    entry_script: Path,
    output_dir: Path,
    build_dir: Path,
    production: bool,
    dry_run: bool,
) -> None:
    """
    Invoke PyInstaller in onefile mode using main.py as the entry point.

    We intentionally avoid passing a .spec file here to prevent conflicts
    with makespec options like --specpath.
    """
    if not entry_script.is_file():
        print(f"ERROR: Entry script not found: {entry_script}")
        sys.exit(1)

    output_dir.mkdir(parents=True, exist_ok=True)
    build_dir.mkdir(parents=True, exist_ok=True)

    print(f"Building StockAnalyzer from {entry_script}")
    print(f"Output directory: {output_dir}")
    print(f"Build directory: {build_dir}")
    print(f"Production mode: {production}")

    cmd: list[str] = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onefile",
        "--name",
        "StockAnalyzer",
        "--distpath",
        str(output_dir),
        "--workpath",
        str(build_dir),
        "--specpath",
        str(build_dir),
        str(entry_script),
    ]

    # Optional extra flags for production builds.
    if production:
        # Strip debug symbols for smaller binaries.
        cmd.append("--strip")

    _run(cmd, dry_run=dry_run)

    print("PyInstaller build completed.")
    # At this point, the CI workflow is responsible for packaging the
    # platform-specific artifact from dist/StockAnalyzer*.


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build protected desktop executable for Stock/Crypto Analyzer."
    )

    parser.add_argument(
        "--production",
        action="store_true",
        help="Enable production build settings (e.g., strip symbols).",
    )
    parser.add_argument(
        "--version",
        type=str,
        default="0.0.0",
        help="Version string to embed or log for the build.",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default=str(DEFAULT_OUTPUT_DIR),
        help="Output directory for PyInstaller dist files.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Log actions without executing subprocess calls.",
    )
    parser.add_argument(
        "--requirements",
        type=str,
        metavar="PATH",
        help=(
            "Optional explicit path to requirements file. "
            "If omitted, a platform-aware search is used with fallback to requirements.txt."
        ),
    )

    args = parser.parse_args()

    print(f"StockAnalyzer build version: {args.version}")
    requirements_file = _find_requirements_file(args.requirements)

    _install_requirements(requirements_file, dry_run=args.dry_run)
    _encrypt_configuration(dry_run=args.dry_run)

    entry_script = DEFAULT_ENTRY
    output_dir = Path(args.output_dir).resolve()
    build_dir = DEFAULT_BUILD_DIR

    _build_with_pyinstaller(
        entry_script=entry_script,
        output_dir=output_dir,
        build_dir=build_dir,
        production=bool(args.production),
        dry_run=bool(args.dry_run),
    )

    print("Protected desktop build finished successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
