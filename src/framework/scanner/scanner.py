"""Repository Scanner service.

Part of the Repository Intelligence Layer (Sprint 2).
"""

import fnmatch
import os
import re
import shutil
import tempfile
import zipfile
from datetime import datetime, timezone
from typing import Any, List, Optional
from framework.config.config import FrameworkConfig
from framework.exceptions import (
    RepositoryNotFoundError,
    UnsupportedRepositoryError,
    InvalidRepositoryStructureError,
)
from framework.interfaces.interfaces import Analyzer
from framework.models.manifest import (
    DirectoryMetadata,
    FileMetadata,
    RepositoryManifest,
    RepositoryMetadata,
)
from framework.types import RepositoryType
from framework.scanner.language_detector import LanguageDetector
from framework.utils.helpers import compute_file_sha256
from framework.utils.logging import setup_logger

logger = setup_logger(__name__)


class RepositoryScanner(Analyzer):
    """Component responsible for analyzing folders, zip files, and git metadata."""

    def __init__(self, config: Optional[FrameworkConfig] = None) -> None:
        """Initialize RepositoryScanner with configurations.

        Args:
            config: FrameworkConfig instance.
        """
        self._config: FrameworkConfig = config or FrameworkConfig()
        self._language_detector = LanguageDetector()
        self._temp_dirs: List[str] = []
        logger.debug("RepositoryScanner initialized")

    def initialize(self, config: Any) -> None:
        """Initialize configurations.

        Args:
            config: FrameworkConfig settings.
        """
        if isinstance(config, FrameworkConfig):
            self._config = config

    def execute(self, context: Any) -> RepositoryManifest:
        """Scan the repository path in ExecutionContext and update/generate manifest.

        Args:
            context: ExecutionContext runtime reference.

        Returns:
            The generated RepositoryManifest.
        """
        raise NotImplementedError(
            "Scanner execution should be called via scan() method"
        )

    def validate(self) -> bool:
        """Validate output format compliance."""
        return True

    def cleanup(self) -> None:
        """Clean up extracted zip files and temporary directories."""
        for temp_dir in self._temp_dirs:
            if os.path.exists(temp_dir):
                try:
                    logger.info("Cleaning up temporary directory: %s", temp_dir)
                    shutil.rmtree(temp_dir)
                except Exception as e:
                    logger.warning(
                        "Failed to remove temporary directory '%s': %s",
                        temp_dir,
                        str(e),
                    )
        self._temp_dirs.clear()

    def scan(
        self, repo_path: str, repo_type: Optional[RepositoryType] = None
    ) -> RepositoryManifest:
        """Recursively scan a repository source path and build its manifest.

        Args:
            repo_path: The target filesystem path (local directory or zip file).
            repo_type: Explicit RepositoryType override.

        Returns:
            A populated RepositoryManifest.

        Raises:
            RepositoryNotFoundError: If the target path does not exist.
            UnsupportedRepositoryError: If path is format is invalid.
        """
        start_time = datetime.now(timezone.utc)
        logger.info("Starting repository scan for path: %s", repo_path)

        if not os.path.exists(repo_path):
            raise RepositoryNotFoundError(
                f"Repository path '{repo_path}' does not exist."
            )

        # Determine type
        detected_type = repo_type
        if not detected_type:
            if os.path.isdir(repo_path):
                # Check if it has a .git folder
                if os.path.exists(os.path.join(repo_path, ".git")):
                    detected_type = RepositoryType.GIT
                else:
                    detected_type = RepositoryType.LOCAL
            elif zipfile.is_zipfile(repo_path):
                detected_type = RepositoryType.ZIP
            else:
                raise UnsupportedRepositoryError(
                    f"Format of repository path '{repo_path}' is not supported."
                )

        target_scan_path = repo_path

        # If zip, extract first
        if detected_type == RepositoryType.ZIP:
            target_scan_path = self._extract_zip(repo_path)

        # Discovered files/directories lists
        files_metadata: List[FileMetadata] = []
        dirs_metadata: List[DirectoryMetadata] = []
        ignored_files_count = 0

        # Run scanner traversal
        ignored_patterns = self._config.scanner.default_ignored_paths

        for root, dirs, files in os.walk(target_scan_path):
            # Check if directory should be skipped
            rel_dir_path = os.path.relpath(root, target_scan_path)
            if rel_dir_path == ".":
                rel_dir_path = ""

            # Prune directory search if matching ignored patterns
            skip_dir = False
            for pattern in ignored_patterns:
                if pattern in rel_dir_path.split(os.sep) or rel_dir_path == pattern:
                    skip_dir = True
                    break

            if skip_dir:
                dirs[:] = []  # Don't walk directories inside this ignored dir
                continue

            # Populate Directory Metadata
            py_count = sum(1 for f in files if f.endswith(".py"))
            child_dirs = [
                os.path.join(rel_dir_path, d).replace(os.sep, "/") for d in dirs
            ]
            dir_meta = DirectoryMetadata(
                directory_name=(
                    os.path.basename(root)
                    if rel_dir_path
                    else os.path.basename(target_scan_path)
                ),
                relative_path=(
                    rel_dir_path.replace(os.sep, "/") if rel_dir_path else "/"
                ),
                absolute_path=os.path.abspath(root).replace(os.sep, "/"),
                parent_directory=(
                    os.path.dirname(rel_dir_path).replace(os.sep, "/")
                    if rel_dir_path
                    else None
                ),
                child_directories=child_dirs,
                python_files=py_count,
                total_files=len(files),
            )
            dirs_metadata.append(dir_meta)

            for file in files:
                rel_file_path = os.path.join(rel_dir_path, file).replace(os.sep, "/")
                abs_file_path = os.path.join(root, file).replace(os.sep, "/")

                # Check ignore rules
                is_ignored = False
                for pattern in ignored_patterns:
                    if pattern in rel_file_path.split("/") or fnmatch.fnmatch(
                        file, pattern
                    ):
                        is_ignored = True
                        break

                if is_ignored:
                    ignored_files_count += 1
                    continue

                try:
                    size = os.path.getsize(abs_file_path)
                    content_hash = compute_file_sha256(abs_file_path)
                    mtime = datetime.fromtimestamp(
                        os.path.getmtime(abs_file_path), tz=timezone.utc
                    )
                    lang = self._language_detector.detect_language(file)

                    file_meta = FileMetadata(
                        file_path=rel_file_path,
                        absolute_path=abs_file_path,
                        file_name=file,
                        extension=os.path.splitext(file)[1],
                        language=lang,
                        size_bytes=size,
                        content_hash=content_hash,
                        last_modified=mtime,
                        is_entry_point=file
                        in ("main.py", "app.py", "cli.py", "handler.py"),
                    )
                    files_metadata.append(file_meta)
                except Exception as e:
                    logger.warning(
                        "Failed to gather metadata for file '%s': %s",
                        rel_file_path,
                        str(e),
                    )

        if not files_metadata:
            raise InvalidRepositoryStructureError(
                "Repository scanner found no valid source files. File list cannot be empty."
            )

        # Heuristic frameworks / language list detection
        scanned_rel_paths = [f.file_path for f in files_metadata]
        unique_languages = self._language_detector.detect_repository_languages(
            scanned_rel_paths
        )
        detected_frameworks = self._language_detector.detect_frameworks(
            target_scan_path, scanned_rel_paths
        )

        # Resolve Git Metadata if applicable
        git_url, branch, commit = self._resolve_git_metadata(
            repo_path if detected_type != RepositoryType.ZIP else target_scan_path
        )

        end_time = datetime.now(timezone.utc)
        scan_duration = (end_time - start_time).total_seconds()

        repo_meta = RepositoryMetadata(
            repository_name=os.path.basename(os.path.abspath(repo_path)),
            owner=None,
            git_url=git_url,
            current_branch=branch or "main",
            latest_commit=commit,
            total_files=len(files_metadata) + ignored_files_count,
            source_files=len(files_metadata),
            ignored_files=ignored_files_count,
            scan_duration=scan_duration,
            created_at=start_time,
        )

        manifest = RepositoryManifest(
            repository_name=repo_meta.repository_name,
            repository_path=os.path.abspath(repo_path).replace(os.sep, "/"),
            repository_type=detected_type,
            default_branch=branch or "main",
            languages=unique_languages,
            frameworks=detected_frameworks,
            metadata=repo_meta,
            files=files_metadata,
            directories=dirs_metadata,
            entry_points=[f.file_path for f in files_metadata if f.is_entry_point],
            config_files=[
                f.file_path
                for f in files_metadata
                if f.file_name in ("pyproject.toml", "requirements.txt", "package.json")
            ],
            scan_timestamp=end_time,
        )

        logger.info(
            "Repository scan completed in %0.2f seconds. Discovered %d files.",
            scan_duration,
            len(files_metadata),
        )
        return manifest

    def _extract_zip(self, zip_path: str) -> str:
        """Extract a zip archive into a temporary directory inside the workspace.

        Args:
            zip_path: Path to the zip file.

        Returns:
            The absolute path of the extracted folder.
        """
        # Create temp folder inside current directory (workspace)
        base_dir = os.path.dirname(os.path.abspath(zip_path))
        temp_dir = tempfile.mkdtemp(prefix=".tmp_zip_scan_", dir=base_dir)
        self._temp_dirs.append(temp_dir)

        logger.info("Extracting ZIP archive '%s' to '%s'", zip_path, temp_dir)
        try:
            with zipfile.ZipFile(zip_path, "r") as zip_ref:
                zip_ref.extractall(temp_dir)
            return temp_dir
        except Exception as e:
            raise UnsupportedRepositoryError(
                f"Failed to extract zip archive '{zip_path}': {str(e)}"
            )

    def _resolve_git_metadata(
        self, local_path: str
    ) -> tuple[Optional[str], Optional[str], Optional[str]]:
        """Extract git URL, current branch, and latest commit hash directly from the filesystem.

        Args:
            local_path: Local folder path.

        Returns:
            Tuple of (git_url, branch, commit_hash).
        """
        git_dir = os.path.join(local_path, ".git")
        if not os.path.exists(git_dir):
            return None, None, None

        git_url: Optional[str] = None
        branch: Optional[str] = None
        commit: Optional[str] = None

        # Parse HEAD branch
        head_path = os.path.join(git_dir, "HEAD")
        if os.path.exists(head_path):
            try:
                with open(head_path, "r", encoding="utf-8") as f:
                    ref_line = f.read().strip()
                if ref_line.startswith("ref:"):
                    ref_path = ref_line.split("ref:")[1].strip()
                    branch = os.path.basename(ref_path)
                    # Read commit hash of the branch
                    commit_file = os.path.join(git_dir, ref_path)
                    if os.path.exists(commit_file):
                        with open(commit_file, "r", encoding="utf-8") as f:
                            commit = f.read().strip()
                else:
                    # Detached HEAD (HEAD directly contains commit hash)
                    commit = ref_line
            except Exception as e:
                logger.warning("Error parsing git HEAD: %s", str(e))

        # Parse config for URL
        config_path = os.path.join(git_dir, "config")
        if os.path.exists(config_path):
            try:
                with open(config_path, "r", encoding="utf-8") as f:
                    content = f.read()
                # Find origin URL using regex
                match = re.search(
                    r'\[remote\s+"origin"\]\s*\n\s*url\s*=\s*([^\n\s]+)', content
                )
                if match:
                    git_url = match.group(1).strip()
            except Exception as e:
                logger.warning("Error parsing git config: %s", str(e))

        return git_url, branch, commit
