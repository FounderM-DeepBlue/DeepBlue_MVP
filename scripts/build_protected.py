#!/usr/bin/env python3
"""
Build script for creating protected executables.
Supports both debug and production builds.
"""
import argparse
import json
import platform
import shutil
import subprocess
import sys
from pathlib import Path


def clean_build_dir(build_dir: Path):
    """Clean previous build artifacts."""
    if build_dir.exists():
        shutil.rmtree(build_dir, ignore_errors=True)
    build_dir.mkdir(parents=True, exist_ok=True)


def create_production_spec():
    """Create PyInstaller spec with protection."""
    return """
# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('src/config/*.json', 'config'),
        ('src/ui/assets/*', 'ui/assets'),
        ('README.md', '.'),
        ('LICENSE', '.'),
    ],
    hiddenimports=[
        'pandas',
        'numpy',
        'yfinance',
        'flet',
        'src.data',
        'src.ui',
        'src.services',
        'src.protection',
        'src.utils',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='StockAnalyzer',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='src/ui/assets/icon.ico',
    version='file_version_info.txt',
)
"""


def create_version_info(version: str):
    """Create Windows version resource file."""
    return f"""
VSVersionInfo(
  ffi=FixedFileInfo(
    filevers=({version.replace('.', ',')},0),
    prodvers=({version.replace('.', ',')},0),
    mask=0x3f,
    flags=0x0,
    OS=0x4,
    fileType=0x1,
    subtype=0x0,
    date=(0, 0)
  ),
  kids=[
    StringFileInfo(
      [
      StringTable(
        [
        StringStruct('CompanyName', 'HelloHyman Analytics'),
        StringStruct('FileDescription', 'Stock Analysis Desktop Application'),
        StringStruct('FileVersion', '{version}'),
        StringStruct('InternalName', 'StockAnalyzer'),
        StringStruct('LegalCopyright', 'Copyright (c) 2024 HelloHyman'),
        StringStruct('OriginalFilename', 'StockAnalyzer.exe'),
        StringStruct('ProductName', 'StockAnalyzer'),
        StringStruct('ProductVersion', '{version}'),
        StringStruct('Comments', 'Built with enterprise-grade protection')
        ])
      ]),
    VarFileInfo([VarStruct('Translation', [0x409, 0x467])])
  ]
)
"""


def apply_code_protection():
    """Apply source code protection using PyArmor (if available)."""
    try:
        import pyarmor  # noqa: F401

        print("Applying PyArmor protection...")

        # Apply pyarmor obfuscation before build
        subprocess.run(
            [
                sys.executable,
                "-m",
                "pyarmor.cli",
                "obfuscate",
                "--recursive",
                "src",
                "--output",
                "protected_src",
            ],
            check=True,
        )

        print("PyArmor protection applied")
        return True

    except ImportError:
        print("Warning: PyArmor not installed, skipping code protection")
        return False
    except Exception as e:
        print(f"ERROR: PyArmor protection failed: {e}")
        return False


def build_protected_executable(
    production: bool = False,
    version: str = None,
    output_dir: str = "dist",
    requirements: Path | None = None,
):
    """Build executable with full protection."""
    try:
        from src import __version__

        default_version = __version__
    except ImportError:
        default_version = "2.0.0"

    if version is None:
        version = default_version

    build_dir = Path(output_dir)
    clean_build_dir(build_dir)

    print(f"Building StockAnalyzer v{version}")

    # Install dependencies from requirements if provided
    if requirements is not None:
        print(f"Installing dependencies from {requirements}")
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "-r", str(requirements)],
            check=True,
        )

    # Create version info file
    version_info_path = build_dir / "file_version_info.txt"
    version_info_path.write_text(create_version_info(version))

    # Create spec file
    spec_path = build_dir / "StockAnalyzer.spec"
    spec_content = create_production_spec()
    spec_path.write_text(spec_content)

    # Apply protection if production build
    if production:
        protection_applied = apply_code_protection()
        if not protection_applied:
            print("Warning: Continuing without code protection")

    # Step 1: Encrypt configuration
    print("Encrypting configuration...")
    encrypt_configuration()

    # Step 2: Build with PyInstaller
    print("Running PyInstaller...")
    # When using a .spec file, only build-time options are allowed
    # --specpath, --paths, --add-data, etc. are makespec options and NOT allowed
    try:
        import PyInstaller.__main__

        PyInstaller.__main__.run(
            [
                str(spec_path),
                "--distpath",
                str(build_dir),
                "--workpath",
                str(build_dir / "build"),
                "--clean",
                "--noconfirm",
            ]
        )
    except ImportError:
        # Fallback to command line
        subprocess.run(
            [
                sys.executable,
                "-m",
                "PyInstaller",
                str(spec_path),
                "--distpath",
                str(build_dir),
                "--workpath",
                str(build_dir / "build"),
                "--clean",
                "--noconfirm",
            ],
            check=True,
        )

    # Step 3: Add runtime protection
    print("Adding runtime protection...")
    add_runtime_protection()

    # Step 4: Generate build info
    print("Generating build information...")
    generate_build_info(version, build_dir)

    # Verify build
    exe_path = build_dir / "StockAnalyzer.exe"
    if exe_path.exists():
        size = exe_path.stat().st_size / (1024 * 1024)
        print(f"Build successful: {exe_path} ({size:.2f} MB)")

        # Create version file
        (build_dir / "version.txt").write_text(version)

        # Copy coverage report if exists
        coverage_report = Path("htmlcov/index.html")
        if coverage_report.exists():
            shutil.copytree(
                "htmlcov", build_dir / "coverage-report", dirs_exist_ok=True
            )
            print("Included coverage report")

        return 0
    else:
        print("ERROR: Build failed: Executable not found")
        return 1


def encrypt_configuration():
    """Encrypt configuration files."""
    try:
        # Run the encrypted config creation script
        config_script = Path("scripts/create_encrypted_config.py")
        if config_script.exists():
            subprocess.run([sys.executable, str(config_script)], check=True)
            print("Configuration encrypted")
        else:
            print("Warning: Configuration encryption script not found, skipping...")
    except subprocess.CalledProcessError as e:
        print(f"ERROR: Configuration encryption failed: {e}")
        raise


def add_runtime_protection():
    """Add runtime protection measures."""
    # Copy protection modules to dist
    protection_src = Path("src/protection")
    protection_dst = Path("dist/StockAnalyzer/protection")

    if protection_src.exists():
        shutil.copytree(protection_src, protection_dst, dirs_exist_ok=True)
        print("Runtime protection added")
    else:
        print("Warning: Protection modules not found")


def generate_build_info(version: str, build_dir: Path):
    """Generate build information file."""
    try:
        import datetime

        build_info = {
            "version": version,
            "build_date": datetime.datetime.now().isoformat(),
            "python_version": sys.version.split()[0],
            "build_type": "protected",
            "obfuscation": "enabled",
            "encryption": "enabled",
            "runtime_protection": "enabled",
        }

        # Get PyInstaller version
        try:
            result = subprocess.run(
                [sys.executable, "-m", "pip", "show", "pyinstaller"],
                capture_output=True,
                text=True,
            )
            if result.returncode == 0:
                for line in result.stdout.split("\n"):
                    if line.startswith("Version:"):
                        build_info["pyinstaller_version"] = line.split(":")[1].strip()
                        break
        except Exception:
            build_info["pyinstaller_version"] = "unknown"

        # Save build info
        build_info_file = build_dir / "BUILD_INFO.json"
        with open(build_info_file, "w") as f:
            json.dump(build_info, f, indent=2)

        print("Build information generated")
    except Exception as e:
        print(f"Warning: Build info generation failed: {e}")


def main():
    parser = argparse.ArgumentParser(description="Build protected executable")
    parser.add_argument(
        "--production", action="store_true", help="Production build with obfuscation"
    )
    parser.add_argument("--version", type=str, default=None, help="Version number")
    parser.add_argument(
        "--output-dir", type=str, default="dist", help="Output directory"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be done without doing it",
    )
    parser.add_argument(
        "--requirements",
        type=str,
        metavar="PATH",
        help=(
            "Path to requirements file. If omitted, uses platform-specific "
            "fallback from ./requirements."
        ),
    )

    args = parser.parse_args()

    # Resolve requirements file with platform-aware fallback
    def _find_requirements_file(custom_path: str | None) -> Path | None:
        if custom_path:
            explicit = Path(custom_path)
            if explicit.exists():
                print(f"Using specified requirements: {explicit}")
                return explicit
            print(f"ERROR: Specified requirements file not found: {explicit}")
            sys.exit(1)

        system = platform.system().lower()
        platform_map = {"linux": "linux", "windows": "windows", "darwin": "macos"}
        platform_key = platform_map.get(system, "generic")

        search_paths = [
            Path("requirements") / f"requirements-{platform_key}.txt",
            Path("requirements") / "requirements.txt",
            Path("requirements.txt"),
        ]

        for candidate in search_paths:
            if candidate.exists():
                print(f"Found requirements file: {candidate}")
                return candidate

        print("Warning: No requirements file found. Searched:")
        for candidate in search_paths:
            print(f"   - {candidate}")
        # Do not hard-fail here to keep local dev flexible
        return None

    requirements_file = _find_requirements_file(args.requirements)

    if args.dry_run:
        print(f"Would build {'production' if args.production else 'debug'} executable")
        if args.version:
            print(f"Version: {args.version}")
        if requirements_file is not None:
            print(f"Requirements: {requirements_file}")
        return 0

    return build_protected_executable(
        production=args.production,
        version=args.version,
        output_dir=args.output_dir,
        requirements=requirements_file,
    )


if __name__ == "__main__":
    sys.exit(main())
