"""
Dependency checking and imports for the Stock Analysis Application
"""

from __future__ import annotations

from typing import Any, Callable, ParamSpec, TypeVar

P = ParamSpec("P")
R = TypeVar("R")
DecoratorFactory = Callable[..., Callable[[Callable[P, R]], Callable[P, R]]]
PredicateFactory = Callable[..., Callable[[BaseException], bool]]
WaitStrategyFactory = Callable[..., Callable[[Any], Any]]
retry: DecoratorFactory
retry_if_exception_type: PredicateFactory
wait_exponential: WaitStrategyFactory
stop_after_attempt: WaitStrategyFactory
tenacity_retry: DecoratorFactory

# Check for optional dependencies
# NOTE: This module imports yfinance ONLY for dependency availability checking.
# This is an exception to the architecture rule (config should not import data layer)
# because we need to check if optional dependencies are installed at module load time.
# Actual yfinance usage should go through src/data/yahoo_client.py YahooClient class.
try:
    import yfinance as yf  # noqa: F401 - Imported for availability check only

    YFINANCE_AVAILABLE: bool = True
except ImportError:
    YFINANCE_AVAILABLE = False
    yf = None

try:
    import plotly.graph_objects as go
    import plotly.subplots as sp
    from plotly.offline import plot

    PLOTLY_AVAILABLE: bool = True
except ImportError:
    PLOTLY_AVAILABLE = False
    go = None
    sp = None
    plot = None


def _identity_decorator(
    *args: Any, **kwargs: Any
) -> Callable[[Callable[P, R]], Callable[P, R]]:
    def decorator(func: Callable[P, R]) -> Callable[P, R]:
        return func

    return decorator


def _always_false_predicate(
    *args: Any, **kwargs: Any
) -> Callable[[BaseException], bool]:
    def predicate(_exc: BaseException) -> bool:
        return False

    return predicate


def _passthrough_callable(*args: Any, **kwargs: Any) -> Callable[[Any], Any]:
    def handler(value: Any) -> Any:
        return value

    return handler


# Optional retry dependencies
try:
    import retry as _retry_module
except ImportError:
    RETRY_AVAILABLE: bool = False
    retry = _identity_decorator
    retry_if_exception_type = _always_false_predicate
else:
    RETRY_AVAILABLE = True
    retry = getattr(_retry_module, "retry", _identity_decorator)
    retry_if_exception_type = getattr(
        _retry_module, "retry_if_exception_type", _always_false_predicate
    )

try:
    import tenacity as _tenacity_module
except ImportError:
    TENACITY_AVAILABLE: bool = False
    wait_exponential = _passthrough_callable
    stop_after_attempt = _passthrough_callable
    tenacity_retry = _identity_decorator
else:
    TENACITY_AVAILABLE = True
    wait_exponential = getattr(
        _tenacity_module, "wait_exponential", _passthrough_callable
    )
    stop_after_attempt = getattr(
        _tenacity_module, "stop_after_attempt", _passthrough_callable
    )
    tenacity_retry = getattr(_tenacity_module, "retry", _identity_decorator)
