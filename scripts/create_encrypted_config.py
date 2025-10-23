"""
Script to create encrypted configuration file.
"""
import sys
import os
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from protection.api_encryption import APIKeyProtector

def create_encrypted_config():
    """Create encrypted configuration file."""
    
    # Configuration to encrypt
    config = {
        'api_endpoints': {
            'yahoo_finance': 'https://query1.finance.yahoo.com/v8/finance/chart/',
            'backup_endpoint': 'https://query2.finance.yahoo.com/v8/finance/chart/'
        },
        'rate_limits': {
            'max_requests_per_second': 2.0,
            'max_requests_per_minute': 120
        },
        'cache_settings': {
            'ttl_seconds': 300,
            'max_size_mb': 100
        },
        'protection_settings': {
            'enable_runtime_guard': True,
            'enable_algorithm_protection': True,
            'anti_debugging': True
        }
    }
    
    # Create protector
    protector = APIKeyProtector()
    
    # Encrypt configuration
    encrypted_config = protector.encrypt_config(config)
    
    # Save encrypted config
    config_dir = Path("config")
    config_dir.mkdir(exist_ok=True)
    
    config_file = config_dir / "encrypted_config.json"
    
    import json
    with open(config_file, 'w') as f:
        json.dump({'encrypted_data': encrypted_config}, f)
    
    print(f"✅ Encrypted configuration created: {config_file}")
    print(f"🔑 Master password: {protector.master_password}")
    print("⚠️  Save this password securely - it's needed to decrypt the config!")

if __name__ == "__main__":
    create_encrypted_config()
