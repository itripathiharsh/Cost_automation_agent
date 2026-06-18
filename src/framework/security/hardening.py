"""Security Hardener component to prevent path traversals, mask secrets, and validate plugins.

Part of Sprint 7 - Security Hardening.
"""

import os
import re
import tempfile
from typing import Any, Optional

from framework.exceptions import SecurityError
from framework.utils.logging import setup_logger

logger = setup_logger(__name__)

# Basic patterns for credentials/tokens
SECRET_PATTERNS = [
    re.compile(
        r"(api_key|password|secret|token|passwd|private_key|credential)\s*[:=]\s*['\"]([^'\"]+)['\"]",
        re.IGNORECASE,
    ),
    re.compile(r"(Bearer\s+[a-zA-Z0-9_\-\.]+)", re.IGNORECASE),
    re.compile(r"(sk-[a-zA-Z0-9]{20,})"),  # OpenAI legacy / generic API keys
]


class SecurityHardener:
    """Provides path traversal checks, secret masking, configuration validation, and secure temporary directories."""

    def __init__(self, workspace_root: Optional[str] = None) -> None:
        """Initialize SecurityHardener.

        Args:
            workspace_root: Absolute base path representing safe boundaries. Defaults to current directory.
        """
        root = workspace_root or os.getcwd()
        self.workspace_root = os.path.abspath(root).replace(os.sep, "/")
        logger.info(
            "SecurityHardener initialised with workspace root: %s", self.workspace_root
        )

    def validate_safe_path(self, target_path: str) -> str:
        """Verifies that a target file or folder resides within the boundaries of the workspace root.

        Args:
            target_path: File system path to check.

        Returns:
            The resolved absolute safe path.

        Raises:
            SecurityError: If path tries to traverse outside the workspace root boundaries.
        """
        abs_target = os.path.abspath(target_path).replace(os.sep, "/")
        if not abs_target.startswith(self.workspace_root):
            raise SecurityError(
                f"Path traversal detected! Path '{target_path}' resolves outside the allowed root: '{self.workspace_root}'"
            )
        return abs_target

    def safe_read_file(self, target_path: str) -> str:
        """Reads file contents after verifying the path is safe.

        Args:
            target_path: File system path.

        Returns:
            The string content of the file.
        """
        safe_path = self.validate_safe_path(target_path)
        with open(safe_path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()

    def safe_write_file(self, target_path: str, content: str) -> None:
        """Writes content to a file after verifying the path is safe.

        Args:
            target_path: File system path.
            content: File payload.
        """
        safe_path = self.validate_safe_path(target_path)
        os.makedirs(os.path.dirname(safe_path), exist_ok=True)
        with open(safe_path, "w", encoding="utf-8") as f:
            f.write(content)

    def mask_secrets(self, text: str) -> str:
        """Redacts sensitive patterns (passwords, api keys, authorization headers) from outputs or log messages.

        Args:
            text: Input string.

        Returns:
            Sanitized string with secrets masked as [REDACTED].
        """
        masked = text
        for pattern in SECRET_PATTERNS:
            # We want to replace the captured group/secret value with [REDACTED]
            # Since regexes differ in captures, we do a find/replace loop
            for match in pattern.finditer(masked):
                if len(match.groups()) >= 2:
                    # Capture 2 is the secret value
                    secret_val = match.group(2)
                    masked = masked.replace(secret_val, "********")
                else:
                    # Replace the entire match
                    secret_val = match.group(0)
                    masked = masked.replace(secret_val, "[REDACTED]")
        return masked

    def create_secure_temp_directory(self) -> str:
        """Create a secure temporary directory residing inside the workspace boundaries.

        Returns:
            Path of the generated temp directory.
        """
        base_dir = os.path.join(self.workspace_root, ".governance/tmp")
        os.makedirs(base_dir, exist_ok=True)
        temp_dir = tempfile.mkdtemp(prefix="secure_tmp_", dir=base_dir)
        logger.debug("Created secure temporary directory at: %s", temp_dir)
        return temp_dir

    def validate_config_values(self, config_data: dict[str, Any]) -> None:
        """Applies schema sanity checks on custom plugin definitions or configuration structures.

        Args:
            config_data: Configuration dict.

        Raises:
            SecurityError: If configurations contain invalid options or malicious keys.
        """
        # Validate that timeout values are within acceptable bounds
        llm_timeout = config_data.get("llm", {}).get("timeout_seconds")
        if llm_timeout is not None and (
            not isinstance(llm_timeout, int) or llm_timeout <= 0 or llm_timeout > 300
        ):
            raise SecurityError(
                "Configuration error: LLM timeout must be between 1 and 300 seconds."
            )

        # Ensure active_plugins paths are strings and do not point outside src/framework
        active_plugins = config_data.get("plugins", {}).get("active_plugins", [])
        for p in active_plugins:
            if not isinstance(p, str) or ".." in p or "/" in p or "\\" in p:
                raise SecurityError(
                    f"Configuration error: Invalid active plugin name reference '{p}'."
                )
