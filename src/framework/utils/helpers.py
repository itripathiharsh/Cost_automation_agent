"""Generic foundation helper utilities for Repository Governance Framework.

Includes hash functions, uuid helpers, time functions, and core constants.
"""

import hashlib
import os
from datetime import datetime, timezone
from uuid import UUID, uuid4
from framework.utils.logging import setup_logger

logger = setup_logger(__name__)

# --- Core Framework Constants ---
FRAMEWORK_NAME = "repository-governance-framework"
DEFAULT_CONFIG_PATH = "configs/framework.yaml"
DEFAULT_PYTHON_VERSION = "3.11"


def generate_uuid() -> UUID:
    """Generate a cryptographically safe unique UUID v4 identifier.

    Returns:
        A unique UUID object.
    """
    new_uuid = uuid4()
    logger.debug("Generated UUID: %s", new_uuid)
    return new_uuid


def get_current_utc_time() -> datetime:
    """Retrieve the current UTC timestamp with timezone awareness.

    Returns:
        A timezone-aware datetime instance in UTC.
    """
    return datetime.now(timezone.utc)


def compute_sha256(content: str) -> str:
    """Compute the SHA256 hex digest for a given string content.

    Args:
        content: The input string.

    Returns:
        The computed SHA256 hex digest string.
    """
    hash_obj = hashlib.sha256(content.encode("utf-8"))
    return hash_obj.hexdigest()


def compute_file_sha256(file_path: str) -> str:
    """Compute the SHA256 hex digest for a file.

    Args:
        file_path: Path to the target file.

    Returns:
        The SHA256 hex digest string, or empty string on error.

    Raises:
        FileNotFoundError: If the file does not exist.
    """
    if not os.path.exists(file_path):
        logger.error("File not found for hash calculation: %s", file_path)
        raise FileNotFoundError(f"File '{file_path}' does not exist.")

    sha256_hash = hashlib.sha256()
    try:
        with open(file_path, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()
    except Exception as e:
        logger.error(
            "Error reading file '%s' for hash calculation: %s", file_path, str(e)
        )
        raise
