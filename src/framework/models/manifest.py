"""Repository Manifest and Directory/File Metadata Models.

Part of the Core Data Models (Phase 1, Part 1).
"""

import logging
from datetime import datetime
from typing import List, Optional
from uuid import UUID, uuid4
from pydantic import BaseModel, Field, field_validator
from framework.types import RepositoryType

logger = logging.getLogger(__name__)


class FileMetadata(BaseModel):
    """Metadata representing a source file in the repository scanner."""

    file_id: UUID = Field(default_factory=uuid4)
    file_path: str = Field(..., min_length=1)
    absolute_path: str = Field(..., min_length=1)
    file_name: str = Field(..., min_length=1)
    extension: str
    language: str = Field(..., min_length=1)
    size_bytes: int
    content_hash: str = Field(..., min_length=1)
    last_modified: datetime
    is_entry_point: bool = False
    ignored: bool = False
    parser: Optional[str] = None

    @field_validator("size_bytes")
    @classmethod
    def validate_size(cls, v: int) -> int:
        """Validate that file size is non-negative."""
        if v < 0:
            raise ValueError("file size cannot be negative")
        return v


class DirectoryMetadata(BaseModel):
    """Metadata representing the directory structure of the repository."""

    directory_id: UUID = Field(default_factory=uuid4)
    directory_name: str = Field(..., min_length=1)
    relative_path: str = Field(..., min_length=1)
    absolute_path: str = Field(..., min_length=1)
    parent_directory: Optional[str] = None
    child_directories: List[str] = Field(default_factory=list)
    python_files: int = 0
    total_files: int = 0

    @field_validator("python_files", "total_files")
    @classmethod
    def validate_file_counts(cls, v: int) -> int:
        """Validate that directory file counts are non-negative."""
        if v < 0:
            raise ValueError("file counts cannot be negative")
        return v


class RepositoryMetadata(BaseModel):
    """Identity and statistics metadata for a parsed repository."""

    repository_id: UUID = Field(default_factory=uuid4)
    repository_name: str = Field(..., min_length=1)
    owner: Optional[str] = None
    git_url: Optional[str] = None
    current_branch: str = Field(..., min_length=1)
    latest_commit: Optional[str] = None
    total_files: int = 0
    source_files: int = 0
    ignored_files: int = 0
    scan_duration: float = 0.0
    created_at: datetime = Field(default_factory=datetime.utcnow)

    @field_validator("total_files", "source_files", "ignored_files")
    @classmethod
    def validate_file_counts(cls, v: int) -> int:
        """Validate that repository file counts are non-negative."""
        if v < 0:
            raise ValueError("file counts cannot be negative")
        return v

    @field_validator("scan_duration")
    @classmethod
    def validate_duration(cls, v: float) -> float:
        """Validate that scan duration is non-negative."""
        if v < 0.0:
            raise ValueError("scan_duration cannot be negative")
        return v


class RepositoryManifest(BaseModel):
    """Master manifest class aggregating all information from a repository scan."""

    repository_name: str = Field(..., min_length=1)
    repository_path: str = Field(..., min_length=1)
    repository_type: RepositoryType
    default_branch: str = Field(..., min_length=1)
    languages: List[str]
    frameworks: List[str] = Field(default_factory=list)
    python_version: Optional[str] = None
    metadata: RepositoryMetadata
    files: List[FileMetadata] = Field(default_factory=list)
    directories: List[DirectoryMetadata] = Field(default_factory=list)
    entry_points: List[str] = Field(default_factory=list)
    config_files: List[str] = Field(default_factory=list)
    ignored_paths: List[str] = Field(default_factory=list)
    scan_timestamp: datetime = Field(default_factory=datetime.utcnow)

    @field_validator("languages")
    @classmethod
    def validate_languages(cls, v: List[str]) -> List[str]:
        """Validate languages list is not empty."""
        if not v:
            raise ValueError("languages cannot be empty")
        return v

    @field_validator("files")
    @classmethod
    def validate_files(cls, v: List[FileMetadata]) -> List[FileMetadata]:
        """Validate files list is not empty."""
        if not v:
            raise ValueError("file list cannot be empty")
        return v
