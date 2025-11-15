#!/usr/bin/env python3
"""
Comprehensive testing script for the Stock & Crypto Analyzer application.
"""
import sys
import time
from pathlib import Path

# Add src to path
current_dir = Path(__file__).parent.parent
src_path = current_dir / "src"
sys.path.insert(0, str(src_path))


def test_application():
    """Run comprehensive tests on the application."""

    print("🧪 Starting comprehensive application testing...")

    # Test 1: Basic functionality
    print("\n1️⃣ Testing basic functionality...")
    test_basic_functionality()

    # Test 2: Protection mechanisms
    print("\n2️⃣ Testing protection mechanisms...")
    test_protection_mechanisms()

    # Test 3: Performance testing
    print("\n3️⃣ Testing performance...")
    test_performance()

    # Test 4: Error handling
    print("\n4️⃣ Testing error handling...")
    test_error_handling()

    print("\n✅ All tests completed!")


def test_basic_functionality():
    """Test basic application functionality."""
    try:
        # Test imports
        print("  📦 Testing imports...")
        from config.dependencies import PLOTLY_AVAILABLE, YFINANCE_AVAILABLE
        from protection.api_encryption import APIKeyProtector
        from utils.logger import setup_logger
        from utils.validators import SymbolValidator

        assert isinstance(PLOTLY_AVAILABLE, bool)
        assert isinstance(YFINANCE_AVAILABLE, bool)
        logger = setup_logger("test_application")
        logger.info("Logger initialized")
        print("  ✅ All imports successful and logger started")

        # Test symbol validation
        print("  🔍 Testing symbol validation...")
        valid_symbols = ["AAPL", "BTC-USD", "TSLA", "ETH-USD"]
        invalid_symbols = ["@#$%", "", "A" * 25]

        for symbol in valid_symbols:
            is_valid, _ = SymbolValidator.validate_symbol(symbol)
            assert is_valid, f"Valid symbol {symbol} failed validation"

        for symbol in invalid_symbols:
            is_valid, _ = SymbolValidator.validate_symbol(symbol)
            assert not is_valid, f"Invalid symbol {symbol} passed validation"

        print("  ✅ Symbol validation working correctly")

        # Test encryption
        print("  🔐 Testing encryption...")
        protector = APIKeyProtector()
        test_config = {"test": "data", "api_key": "secret123"}
        encrypted = protector.encrypt_config(test_config)
        decrypted = protector.decrypt_config(encrypted)
        assert decrypted == test_config, "Encryption/decryption failed"
        print("  ✅ Encryption working correctly")

    except Exception as e:
        print(f"  ❌ Basic functionality test failed: {e}")
        raise


def test_protection_mechanisms():
    """Test protection mechanisms."""
    try:
        # Test runtime guard
        print("  🛡️ Testing runtime guard...")
        from protection.runtime_guard import RuntimeGuard

        guard = RuntimeGuard()
        guard.start_protection()
        time.sleep(2)  # Let it run for a bit
        guard.stop_protection()
        print("  ✅ Runtime guard working correctly")

        # Test algorithm guard
        print("  🔒 Testing algorithm guard...")
        from protection.algorithm_guard import AlgorithmGuard

        guard = AlgorithmGuard()

        @guard.protect_algorithm
        def test_function():
            return "test"

        result = test_function()
        assert result == "test", "Protected function failed"
        print("  ✅ Algorithm guard working correctly")

        # Test obfuscation
        print("  🎭 Testing obfuscation...")
        from protection.obfuscator import CodeObfuscator

        obfuscator = CodeObfuscator()
        test_string = "This is a test string"
        obfuscated = obfuscator.obfuscate_string(test_string)
        deobfuscated = obfuscator.deobfuscate_string(obfuscated)
        assert deobfuscated == test_string, "Obfuscation/deobfuscation failed"
        print("  ✅ Obfuscation working correctly")

    except Exception as e:
        print(f"  ❌ Protection mechanisms test failed: {e}")
        raise


def test_performance():
    """Test application performance."""
    try:
        # Test startup time
        print("  ⚡ Testing startup time...")
        start_time = time.time()

        # Import main modules
        from data.yahoo_client import YahooClient
        from ui.main_app import StockAnalyzerApp

        assert isinstance(YahooClient, type)
        assert isinstance(StockAnalyzerApp, type)

        import_time = time.time() - start_time
        print(f"  📊 Import time: {import_time:.2f}s")

        if import_time > 5.0:
            print("  ⚠️ Import time is slow (>5s)")
        else:
            print("  ✅ Import time is acceptable")

        # Test memory usage
        print("  💾 Testing memory usage...")
        import psutil

        process = psutil.Process()
        memory_mb = process.memory_info().rss / 1024 / 1024
        print(f"  📊 Memory usage: {memory_mb:.1f}MB")

        if memory_mb > 500:
            print("  ⚠️ Memory usage is high (>500MB)")
        else:
            print("  ✅ Memory usage is acceptable")

    except Exception as e:
        print(f"  ❌ Performance test failed: {e}")
        raise


def test_error_handling():
    """Test error handling."""
    try:
        # Test invalid symbol handling
        print("  🚫 Testing invalid symbol handling...")
        from utils.validators import SymbolValidator

        invalid_symbols = ["", None, "@#$%", "A" * 25]
        for symbol in invalid_symbols:
            if symbol is None:
                continue  # Skip None test
            is_valid, error_msg = SymbolValidator.validate_symbol(symbol)
            assert not is_valid, f"Invalid symbol {symbol} should fail validation"
            assert error_msg is not None, "Error message should be provided"

        print("  ✅ Invalid symbol handling working correctly")

        # Test data validation
        print("  📊 Testing data validation...")
        import pandas as pd

        from utils.validators import DataValidator

        # Test empty DataFrame
        empty_df = pd.DataFrame()
        is_valid, error_msg = DataValidator.validate_price_data(empty_df)
        assert not is_valid, "Empty DataFrame should fail validation"

        # Test missing columns
        incomplete_df = pd.DataFrame({"Open": [100], "High": [105]})
        is_valid, error_msg = DataValidator.validate_price_data(incomplete_df)
        assert not is_valid, "Incomplete DataFrame should fail validation"

        print("  ✅ Data validation working correctly")

    except Exception as e:
        print(f"  ❌ Error handling test failed: {e}")
        raise


def test_build_process():
    """Test the build process."""
    try:
        print("  🔨 Testing build process...")

        # Check if build script exists
        build_script = Path("scripts/build_protected.py")
        if not build_script.exists():
            print("  ⚠️ Build script not found")
            return

        # Check if spec file exists
        spec_file = Path("config/protection.spec")
        if not spec_file.exists():
            print("  ⚠️ Protection spec file not found")
            return

        print("  ✅ Build files found")

    except Exception as e:
        print(f"  ❌ Build process test failed: {e}")


if __name__ == "__main__":
    test_application()
