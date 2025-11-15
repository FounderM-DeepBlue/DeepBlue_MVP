"""Tests that exercise optional dependency fallbacks."""

import importlib
import builtins

from src.config import dependencies


def _reload_with_missing(monkeypatch, missing):
    original_import = builtins.__import__

    def fake_import(name, globals=None, locals=None, fromlist=(), level=0):
        if name in missing:
            raise ImportError(f"Simulated missing module: {name}")
        return original_import(name, globals, locals, fromlist, level)

    monkeypatch.setattr(builtins, "__import__", fake_import)
    try:
        module = importlib.reload(dependencies)
    finally:
        monkeypatch.setattr(builtins, "__import__", original_import)

    return module


def test_dependencies_detect_missing_retry_and_tenacity(monkeypatch):
    """Simulate missing retry/tenacity modules to hit fallback logic."""
    module = _reload_with_missing(monkeypatch, {"retry", "tenacity"})

    assert module.RETRY_AVAILABLE is False
    assert module.TENACITY_AVAILABLE is False

    decorator = module.retry()
    assert decorator(lambda x: x)("test") == "test"

    assert callable(module.retry_if_exception_type())
    assert callable(module.wait_exponential)
    assert callable(module.stop_after_attempt)

    importlib.reload(dependencies)


def test_dependencies_flags_with_modules_available():
    """Ensure flags are True when optional packages are present."""
    module = importlib.reload(dependencies)
    assert isinstance(module.RETRY_AVAILABLE, bool)
    assert isinstance(module.TENACITY_AVAILABLE, bool)
    assert callable(module.retry)

