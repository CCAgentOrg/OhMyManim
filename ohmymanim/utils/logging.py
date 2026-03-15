"""Logging utilities."""

import logging
import sys
from pathlib import Path
from typing import Optional


# Default format
DEFAULT_FORMAT = "%(asctime)s | %(levelname)-8s | %(message)s"
DATE_FORMAT = "%H:%M:%S"


def get_logger(
    name: str,
    level: int = logging.INFO,
    log_file: Optional[str] = None,
    format_str: str = DEFAULT_FORMAT
) -> logging.Logger:
    """Get a configured logger.
    
    Args:
        name: Logger name
        level: Logging level
        log_file: Optional file path for logging
        format_str: Log format string
        
    Returns:
        Configured logger
    """
    logger = logging.getLogger(name)
    logger.setLevel(level)
    
    # Remove existing handlers
    logger.handlers.clear()
    
    # Console handler
    console = logging.StreamHandler(sys.stdout)
    console.setLevel(level)
    console.setFormatter(
        logging.Formatter(format_str, datefmt=DATE_FORMAT)
    )
    logger.addHandler(console)
    
    # File handler if specified
    if log_file:
        Path(log_file).parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(level)
        file_handler.setFormatter(
            logging.Formatter(format_str, datefmt=DATE_FORMAT)
        )
        logger.addHandler(file_handler)
    
    return logger


def set_log_level(logger: logging.Logger, level: int) -> None:
    """Set log level for logger and all handlers.
    
    Args:
        logger: Logger to update
        level: New logging level
    """
    logger.setLevel(level)
    for handler in logger.handlers:
        handler.setLevel(level)


# Default application logger
app_logger = get_logger("ohmymanim")


def debug(msg: str) -> None:
    """Log debug message."""
    app_logger.debug(msg)


def info(msg: str) -> None:
    """Log info message."""
    app_logger.info(msg)


def warning(msg: str) -> None:
    """Log warning message."""
    app_logger.warning(msg)


def error(msg: str) -> None:
    """Log error message."""
    app_logger.error(msg)


def critical(msg: str) -> None:
    """Log critical message."""
    app_logger.critical(msg)
