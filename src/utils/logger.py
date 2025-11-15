"""
Centralized logging configuration for the application.
"""
import logging
import sys
from pathlib import Path
from typing import Optional


def setup_logger(
    name: str = "stock_analyzer",
    level: int = logging.INFO,
    log_file: Optional[Path] = None,
) -> logging.Logger:
    """Setup application logger with file and console handlers."""
    logger = logging.getLogger(name)
    logger.setLevel(level)

    if logger.handlers:
        return logger

    # Console handler - with error handling for executable mode
    console_handler = None
    try:
        # Check if stdout is available and not closed
        if sys.stdout and hasattr(sys.stdout, "write") and not sys.stdout.closed:
            console_handler = logging.StreamHandler(sys.stdout)
        elif sys.stderr and hasattr(sys.stderr, "write") and not sys.stderr.closed:
            # Fallback to stderr if stdout is not available
            console_handler = logging.StreamHandler(sys.stderr)
    except (AttributeError, OSError):
        # If neither stdout nor stderr is available, skip console handler
        pass

    if console_handler:
        console_handler.setLevel(logging.INFO)
        console_formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        )
        console_handler.setFormatter(console_formatter)
        logger.addHandler(console_handler)

    # File handler - with permission error handling
    try:
        if log_file:
            try:
                # Try to create parent directory
                log_file.parent.mkdir(parents=True, exist_ok=True)
            except (PermissionError, OSError) as e:
                # Cannot create log directory, skip file logging
                if console_handler:
                    logger.warning(
                        f"Cannot create log directory: {e}. Using console logging only."
                    )
                return logger

            try:
                file_handler = logging.FileHandler(log_file)
                file_handler.setLevel(logging.DEBUG)
                file_formatter = logging.Formatter(
                    "%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s"
                )
                file_handler.setFormatter(file_formatter)
                logger.addHandler(file_handler)
            except (PermissionError, OSError) as e:
                # Cannot create log file, skip file logging
                if console_handler:
                    logger.warning(
                        f"Cannot create log file: {e}. Using console logging only."
                    )
        else:
            # Default log file in logs directory
            logs_dir = Path("logs")
            try:
                # Try to create logs directory
                logs_dir.mkdir(exist_ok=True)
            except (PermissionError, OSError) as e:
                # Cannot create logs directory, skip file logging
                if console_handler:
                    logger.warning(
                        f"Cannot create logs directory: {e}. Using console logging only."
                    )
                return logger

            try:
                log_file = logs_dir / f"{name}.log"
                file_handler = logging.FileHandler(log_file)
                file_handler.setLevel(logging.DEBUG)
                file_formatter = logging.Formatter(
                    "%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s"
                )
                file_handler.setFormatter(file_formatter)
                logger.addHandler(file_handler)
            except (PermissionError, OSError) as e:
                # Cannot create log file, skip file logging
                if console_handler:
                    logger.warning(
                        f"Cannot create log file: {e}. Using console logging only."
                    )
    except Exception as e:
        # Any other unexpected error, continue with console logging if available
        if console_handler:
            logger.error(
                f"Unexpected error setting up file logging: {e}. Using console logging only."
            )

    return logger
