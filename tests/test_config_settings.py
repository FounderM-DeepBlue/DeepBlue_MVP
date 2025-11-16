"""
Tests for src/config/settings.py module.
"""

from src.config import settings


class TestSettings:
    """Test application settings."""

    def test_app_version_exists(self):
        """Test that APP_VERSION is defined."""
        assert hasattr(settings, "APP_VERSION")
        assert isinstance(settings.APP_VERSION, str)

    def test_app_version_format(self):
        """Test that APP_VERSION follows semantic versioning."""
        version = settings.APP_VERSION
        # Should be in format X.Y.Z
        parts = version.split(".")
        assert len(parts) == 3
        assert all(part.isdigit() for part in parts)

    def test_app_version_value(self):
        """Test that APP_VERSION matches expected value."""
        assert settings.APP_VERSION == "2.0.0"

    def test_app_version_not_empty(self):
        """Test that APP_VERSION is not empty."""
        assert settings.APP_VERSION
        assert len(settings.APP_VERSION) > 0
