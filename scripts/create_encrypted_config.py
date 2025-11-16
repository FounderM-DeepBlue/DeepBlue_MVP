"""
Script to create encrypted configuration file.
"""
import json
import os
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from protection.api_encryption import APIKeyProtector  # noqa: E402


def create_encrypted_config():
    """Create encrypted configuration file."""

    # Configuration to encrypt
    config = {
        "api_endpoints": {
            "yahoo_finance": "https://query1.finance.yahoo.com/v8/finance/chart/",
            "backup_endpoint": "https://query2.finance.yahoo.com/v8/finance/chart/",
        },
        "rate_limits": {"max_requests_per_second": 2.0, "max_requests_per_minute": 120},
        "cache_settings": {"ttl_seconds": 300, "max_size_mb": 100},
        "protection_settings": {
            "enable_runtime_guard": True,
            "enable_algorithm_protection": True,
            "anti_debugging": True,
        },
    }

    # Create protector
    protector = APIKeyProtector()

    # Encrypt configuration
    encrypted_config = protector.encrypt_config(config)

    # Save encrypted config
    config_dir = Path("config")
    config_dir.mkdir(exist_ok=True)

    config_file = config_dir / "encrypted_config.json"

    with open(config_file, "w") as f:
        json.dump({"encrypted_data": encrypted_config}, f)

    print(f"Encrypted configuration created: {config_file}")

    if os.getenv("GITHUB_ACTIONS") == "true":
        # Running in GitHub Actions: do NOT print the actual password
        print("Master password generated and stored. It is not printed in CI logs.")
    else:
        # Local development: show the password so the developer can store it
        print(f"Master password: {protector.master_password}")
        print(
            "WARNING: Save this password securely - it is needed to decrypt the config."
        )


if __name__ == "__main__":
    create_encrypted_config()
