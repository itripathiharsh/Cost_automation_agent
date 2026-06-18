"""Language and framework detection service.

Part of the Repository Intelligence Layer (Sprint 2).
"""

import os
from typing import List
from framework.utils.logging import setup_logger

logger = setup_logger(__name__)

# Extension to language name mapping
EXTENSION_MAP = {
    ".py": "Python",
    ".js": "JavaScript",
    ".jsx": "JavaScript",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".go": "Go",
    ".java": "Java",
    ".rs": "Rust",
    ".rb": "Ruby",
    ".cs": "C#",
    ".cpp": "C++",
    ".c": "C",
    ".sh": "Shell",
    ".yaml": "YAML",
    ".yml": "YAML",
    ".json": "JSON",
    ".md": "Markdown",
}


class LanguageDetector:
    """Helper service to classify programming languages and frameworks from files."""

    def __init__(self) -> None:
        """Initialize detector logger."""
        logger.debug("LanguageDetector initialized")

    def detect_language(self, file_path: str) -> str:
        """Detect language of a file based on extension.

        Args:
            file_path: The file path to inspect.

        Returns:
            The language string name, e.g., 'Python', or 'Unknown'.
        """
        _, ext = os.path.splitext(file_path.lower())
        return EXTENSION_MAP.get(ext, "Unknown")

    def detect_repository_languages(self, file_paths: List[str]) -> List[str]:
        """Aggregate unique detected languages in the file list.

        Args:
            file_paths: List of relative or absolute file paths.

        Returns:
            Sorted list of unique detected languages.
        """
        languages = set()
        for path in file_paths:
            lang = self.detect_language(path)
            if lang != "Unknown":
                languages.add(lang)
        return sorted(list(languages))

    def detect_frameworks(self, repo_path: str, file_paths: List[str]) -> List[str]:
        """Heuristically identify web frameworks used in the scanned repository.

        Checks configuration files and import occurrences.

        Args:
            repo_path: The local repository root.
            file_paths: Discovered file paths.

        Returns:
            List of detected frameworks.
        """
        frameworks = set()

        # Check Python frameworks in requirements.txt or pyproject.toml
        for path in file_paths:
            name = os.path.basename(path)
            full_path = os.path.join(repo_path, path)
            if not os.path.isfile(full_path):
                continue

            if name == "requirements.txt":
                try:
                    with open(full_path, "r", encoding="utf-8", errors="ignore") as f:
                        content = f.read().lower()
                    if "fastapi" in content:
                        frameworks.add("FastAPI")
                    if "django" in content:
                        frameworks.add("Django")
                    if "flask" in content:
                        frameworks.add("Flask")
                except Exception as e:
                    logger.warning("Error reading requirements.txt: %s", str(e))

            elif name == "pyproject.toml":
                try:
                    with open(full_path, "r", encoding="utf-8", errors="ignore") as f:
                        content = f.read().lower()
                    if "fastapi" in content:
                        frameworks.add("FastAPI")
                    if "django" in content:
                        frameworks.add("Django")
                    if "flask" in content:
                        frameworks.add("Flask")
                except Exception as e:
                    logger.warning("Error reading pyproject.toml: %s", str(e))

            elif name == "package.json":
                try:
                    with open(full_path, "r", encoding="utf-8", errors="ignore") as f:
                        content = f.read().lower()
                    if "express" in content:
                        frameworks.add("Express")
                except Exception as e:
                    logger.warning("Error reading package.json: %s", str(e))

            # Spring Boot heuristic (Gradle/Maven build files)
            elif name in ("pom.xml", "build.gradle"):
                try:
                    with open(full_path, "r", encoding="utf-8", errors="ignore") as f:
                        content = f.read().lower()
                    if "spring-boot" in content or "springboot" in content:
                        frameworks.add("Spring Boot")
                except Exception as e:
                    logger.warning("Error reading build files: %s", str(e))

        # Check imports heuristic for Python source files if configs not found
        if not frameworks:
            for path in file_paths:
                if path.endswith(".py"):
                    full_path = os.path.join(repo_path, path)
                    if not os.path.isfile(full_path):
                        continue
                    try:
                        with open(
                            full_path, "r", encoding="utf-8", errors="ignore"
                        ) as f:
                            # Read first 50 lines to detect imports
                            head = "".join([f.readline() for _ in range(50)]).lower()
                        if "from fastapi import" in head or "import fastapi" in head:
                            frameworks.add("FastAPI")
                        if "from django" in head or "import django" in head:
                            frameworks.add("Django")
                        if "from flask import" in head or "import flask" in head:
                            frameworks.add("Flask")
                    except Exception:
                        pass

        return sorted(list(frameworks))
