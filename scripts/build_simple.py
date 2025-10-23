"""
Simple build script for creating executable without obfuscation.
"""
import os
import sys
import subprocess
import shutil
from pathlib import Path
import json

def build_simple_executable():
    """Build executable without obfuscation."""
    
    print("🔨 Building simple executable...")
    
    # Step 1: Clean previous builds
    print("🧹 Cleaning previous builds...")
    clean_build_environment()
    
    # Step 2: Create encrypted configuration
    print("🔑 Creating encrypted configuration...")
    create_encrypted_config()
    
    # Step 3: Build with PyInstaller
    print("🔨 Building executable...")
    build_executable()
    
    # Step 4: Generate build info
    print("📋 Generating build information...")
    generate_build_info()
    
    print("✅ Simple executable built successfully!")

def clean_build_environment():
    """Clean build environment."""
    # Clean build directories
    for dir_name in ['build', 'dist', '__pycache__']:
        if os.path.exists(dir_name):
            shutil.rmtree(dir_name)
            print(f"  🗑️ Removed {dir_name}/")
    
    # Clean Python cache files
    for root, dirs, files in os.walk('.'):
        for dir_name in dirs:
            if dir_name == '__pycache__':
                shutil.rmtree(os.path.join(root, dir_name))
        for file_name in files:
            if file_name.endswith('.pyc'):
                os.remove(os.path.join(root, file_name))

def create_encrypted_config():
    """Create encrypted configuration."""
    try:
        # Run the encrypted config creation script
        config_script = Path("scripts/create_encrypted_config.py")
        if config_script.exists():
            subprocess.run([sys.executable, str(config_script)], check=True)
            print("  ✅ Configuration encrypted")
        else:
            print("  ⚠️ Configuration encryption script not found, creating basic config...")
            # Create basic config
            config_dir = Path("config")
            config_dir.mkdir(exist_ok=True)
            
            basic_config = {
                'api_endpoints': {
                    'yahoo_finance': 'https://query1.finance.yahoo.com/v8/finance/chart/'
                },
                'rate_limits': {
                    'max_requests_per_second': 2.0
                }
            }
            
            config_file = config_dir / "encrypted_config.json"
            with open(config_file, 'w') as f:
                json.dump({'encrypted_data': 'basic_config'}, f)
    except subprocess.CalledProcessError as e:
        print(f"  ❌ Configuration encryption failed: {e}")
        raise

def build_executable():
    """Build executable with PyInstaller."""
    try:
        # Use the original spec file for now
        spec_file = Path("StockCryptoAnalyzer.spec")
        if not spec_file.exists():
            print("  ❌ Spec file not found")
            raise FileNotFoundError("StockCryptoAnalyzer.spec not found")
        
        cmd = [
            sys.executable, '-m', 'PyInstaller',
            str(spec_file),
            '--clean',
            '--noconfirm'
        ]
        subprocess.run(cmd, check=True)
        print("  ✅ Executable built")
    except subprocess.CalledProcessError as e:
        print(f"  ❌ Build failed: {e}")
        raise

def generate_build_info():
    """Generate build information file."""
    try:
        import datetime
        
        build_info = {
            'build_date': datetime.datetime.now().isoformat(),
            'python_version': sys.version.split()[0],
            'build_type': 'simple',
            'obfuscation': 'disabled',
            'encryption': 'basic',
            'runtime_protection': 'enabled'
        }
        
        # Get PyInstaller version
        try:
            result = subprocess.run([sys.executable, '-m', 'pip', 'show', 'pyinstaller'], 
                                  capture_output=True, text=True)
            if result.returncode == 0:
                for line in result.stdout.split('\n'):
                    if line.startswith('Version:'):
                        build_info['pyinstaller_version'] = line.split(':')[1].strip()
                        break
        except Exception:
            build_info['pyinstaller_version'] = 'unknown'
        
        # Save build info
        build_info_file = Path('dist/StockCryptoAnalyzer/BUILD_INFO.json')
        if build_info_file.parent.exists():
            with open(build_info_file, 'w') as f:
                json.dump(build_info, f, indent=2)
            print("  ✅ Build information generated")
        else:
            print("  ⚠️ Build directory not found, skipping build info")
        
    except Exception as e:
        print(f"  ⚠️ Build info generation failed: {e}")

if __name__ == "__main__":
    build_simple_executable()
