"""
Protects sensitive financial algorithms from reverse engineering.
"""
from __future__ import annotations

import functools
import hashlib
import os
import time
from typing import Any, Callable, Dict, ParamSpec, TypeVar

P = ParamSpec("P")
R = TypeVar("R")


class AlgorithmGuard:
    """Protects algorithms with anti-tampering measures."""

    def __init__(self) -> None:
        self.integrity_checks: Dict[str, str] = {}
        self.runtime_checks: Dict[str, float] = {}

    def protect_algorithm(self, func: Callable[P, R]) -> Callable[P, R]:
        """Decorator to protect algorithms with integrity checks."""
        func_name = func.__name__

        # Calculate function hash for integrity checking
        func_code = func.__code__.co_code
        func_hash = hashlib.sha256(func_code).hexdigest()
        self.integrity_checks[func_name] = func_hash

        @functools.wraps(func)
        def protected_wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            # Runtime integrity check
            if not self._verify_integrity(func_name, func):
                raise RuntimeError(f"Algorithm {func_name} has been tampered with")

            # Anti-debugging check
            if self._detect_debugger():
                raise RuntimeError("Debugging detected - execution terminated")

            # Timing attack protection
            start_time = time.time()
            result = func(*args, **kwargs)
            execution_time = time.time() - start_time

            # Log suspicious execution times
            if execution_time > 10.0:  # Adjust threshold as needed
                self._log_suspicious_activity(func_name, execution_time)

            return result

        return protected_wrapper

    def _verify_integrity(self, func_name: str, func: Callable[..., Any]) -> bool:
        """Verify function hasn't been tampered with."""
        if func_name not in self.integrity_checks:
            return True

        current_hash = hashlib.sha256(func.__code__.co_code).hexdigest()
        return current_hash == self.integrity_checks[func_name]

    def _detect_debugger(self) -> bool:
        """Detect if debugger is attached."""
        try:
            # Check for common debugging indicators
            if os.environ.get("PYTHONDEBUG"):
                return True

            # Check process name for debugging tools
            import psutil

            for proc in psutil.process_iter(["name"]):
                name = (proc.info.get("name") or "").lower()
                if any(
                    debugger in name
                    for debugger in ["ollydbg", "x64dbg", "windbg", "ida", "ghidra"]
                ):
                    return True

            return False
        except Exception:
            return False

    def _log_suspicious_activity(self, func_name: str, execution_time: float) -> None:
        """Log suspicious activity."""
        # In production, this would send to a secure logging service
        print(f"WARNING: Suspicious execution time for {func_name}: {execution_time}s")


# Usage example:
guard = AlgorithmGuard()


@guard.protect_algorithm
def calculate_price_forecast(df_ind: Any) -> None:  # pragma: no cover - example
    """Protected price forecasting algorithm."""
    # Your sensitive algorithm here
    return None
