"""Logging setup and utilities for the Repository Governance Framework.

Ensures structured, consistent logs across every module.
"""

import logging
import sys
from typing import Optional


def setup_logger(
    name: str, level: str = "INFO", log_file: Optional[str] = None
) -> logging.Logger:
    """Configure and return a logger with default formatted stream handler.

    Args:
        name: The name of the logger (typically __name__).
        level: The logging level threshold, e.g., 'DEBUG', 'INFO'.
        log_file: Optional filepath to write logs to.

    Returns:
        A configured logging.Logger instance.
    """
    logger = logging.getLogger(name)

    # Avoid adding duplicate handlers if the logger has already been configured
    if logger.handlers:
        return logger

    logger.setLevel(level.upper())
    logger.propagate = False

    formatter = logging.Formatter(
        fmt="%(asctime)s [%(levelname)s] (%(name)s): %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S%z",
    )

    # Console Handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # Optional File Handler
    if log_file:
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    return logger
