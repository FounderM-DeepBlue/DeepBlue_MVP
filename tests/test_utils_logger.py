"""Tests for the shared logger helper."""

import logging

from src.utils.logger import setup_logger


def _cleanup_logger(name: str) -> None:
    logger = logging.getLogger(name)
    for handler in list(logger.handlers):
        logger.removeHandler(handler)


def test_setup_logger_creates_console_and_file(tmp_path):
    """Ensure file handlers are created when a log file is provided."""
    log_file = tmp_path / "test_logger.log"
    logger = setup_logger("test_logger_console_file", log_file=log_file)

    logger.info("Trace to file")
    assert log_file.exists()
    assert any(isinstance(handler, logging.FileHandler) for handler in logger.handlers)

    _cleanup_logger("test_logger_console_file")


def test_setup_logger_reuses_existing_handlers(tmp_path):
    """Calling setup_logger twice should reuse the same handlers."""
    log_file = tmp_path / "second.log"
    logger = setup_logger("reused_logger", log_file=log_file)
    first_handler_count = len(logger.handlers)

    duplicate = setup_logger("reused_logger", log_file=log_file)
    assert duplicate is logger
    assert len(logger.handlers) == first_handler_count

    _cleanup_logger("reused_logger")


def test_setup_logger_handles_file_access_errors(tmp_path, monkeypatch, caplog):
    """Verify the logger continues even when file creation fails."""
    log_file = tmp_path / "locked" / "nested.log"

    class BrokenFileHandler:
        def __init__(self, *_args, **_kwargs):
            raise PermissionError("locked")

    monkeypatch.setattr("src.utils.logger.logging.FileHandler", BrokenFileHandler)
    monkeypatch.setattr(
        "src.utils.logger.Path.mkdir",
        lambda *args, **kwargs: (_ for _ in ()).throw(PermissionError("denied")),
    )

    caplog.set_level(logging.WARNING)
    logger = setup_logger("error_logger", log_file=log_file)
    logger.warning("Fallback annotation")

    assert "Using console logging only" in caplog.text
    _cleanup_logger("error_logger")
