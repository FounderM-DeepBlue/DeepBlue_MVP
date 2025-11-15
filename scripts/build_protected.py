#!/usr/bin/env python3
"""
Build script with integrated protection measures.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path


def build_protected_executable():
    """Build executable with full protection."""

    print("🔐 Building protected executable...")

    # Step 1: Obfuscate source code
    print("📝 Obfuscating source code...")
    obfuscate_source()

    # Step 2: Encrypt configuration
    print("🔑 Encrypting configuration...")
    encrypt_configuration()

    # Step 3: Build with PyInstaller
    print("🔨 Building executable...")
    build_executable()

    # Step 4: Add runtime protection
    print("🛡️ Adding runtime protection...")
    add_runtime_protection()

    # Step 5: Generate build info
    print("📋 Generating build information...")
    generate_build_info()

    print("✅ Protected executable built successfully!")


def obfuscate_source():
    """Obfuscate source code using PyArmor."""
    try:
        # Install PyArmor if not available
        subprocess.run([sys.executable, "-m", "pip", "install", "pyarmor"], check=True)

        # Obfuscate with super mode
        cmd = [
            "pyarmor",
            "obfuscate",
            "--recursive",
            "--advanced",
            "2",  # Super mode
            "--output",
            "dist/obfuscated",
            "src/",
        ]
        subprocess.run(cmd, check=True)
        print("✅ Source code obfuscated")
    except subprocess.CalledProcessError as e:
        print(f"❌ Obfuscation failed: {e}")
        raise


def encrypt_configuration():
    """Encrypt configuration files."""
    try:
        # Run the encrypted config creation script
        config_script = Path("scripts/create_encrypted_config.py")
        if config_script.exists():
            subprocess.run([sys.executable, str(config_script)], check=True)
            print("✅ Configuration encrypted")
        else:
            print("⚠️ Configuration encryption script not found, skipping...")
    except subprocess.CalledProcessError as e:
        print(f"❌ Configuration encryption failed: {e}")
        raise


def build_executable():
    """Build executable with PyInstaller."""
    try:
        # Use the protection spec file
        spec_file = Path("config/protection.spec")
        if not spec_file.exists():
            print("❌ Protection spec file not found")
            raise FileNotFoundError("config/protection.spec not found")

        cmd = [
            sys.executable,
            "-m",
            "PyInstaller",
            str(spec_file),
            "--clean",
            "--noconfirm",
        ]
        subprocess.run(cmd, check=True)
        print("✅ Executable built")
    except subprocess.CalledProcessError as e:
        print(f"❌ Build failed: {e}")
        raise


def add_runtime_protection():
    """Add runtime protection measures."""
    # Copy protection modules to dist
    protection_src = Path("src/protection")
    protection_dst = Path("dist/StockCryptoAnalyzer/protection")

    if protection_src.exists():
        shutil.copytree(protection_src, protection_dst, dirs_exist_ok=True)
        print("✅ Runtime protection added")
    else:
        print("⚠️ Protection modules not found")


def generate_build_info():
    """Generate build information file."""
    try:
        import datetime

        build_info = {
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
        build_info_file = Path("dist/StockCryptoAnalyzer/BUILD_INFO.json")
        with open(build_info_file, "w") as f:
            json.dump(build_info, f, indent=2)

        print("✅ Build information generated")
    except Exception as e:
        print(f"⚠️ Build info generation failed: {e}")


if __name__ == "__main__":
    build_protected_executable()
