"""Dependency Inventory Models representing packages, SDKs, and external service usage.

Part of the Core Data Models (Phase 1, Part 3).
"""

import logging
from datetime import datetime
from typing import List, Optional
from uuid import UUID, uuid4
from pydantic import BaseModel, Field, field_validator
from framework.types import ProviderCategory

logger = logging.getLogger(__name__)


class Provider(BaseModel):
    """Model representing an external third-party paid service provider."""

    provider_id: UUID = Field(default_factory=uuid4)
    provider_name: str = Field(..., min_length=1)
    category: ProviderCategory
    sdk: Optional[str] = None
    version: Optional[str] = None
    pricing_available: bool = False
    supported_models: List[str] = Field(default_factory=list)
    detected_files: List[str] = Field(default_factory=list)


class ProviderUsage(BaseModel):
    """Model representing an individual invocation of an external provider."""

    usage_id: UUID = Field(default_factory=uuid4)
    provider: Provider
    file_path: str = Field(..., min_length=1)
    function_name: str = Field(..., min_length=1)
    line_number: int
    service_type: ProviderCategory
    sdk_call: Optional[str] = None
    record_event_exists: bool = False
    logger_exists: bool = False


class SDKInformation(BaseModel):
    """Model representing third-party SDK dependencies configured in requirements/toml."""

    sdk_name: str = Field(..., min_length=1)
    version: Optional[str] = None
    package_manager: Optional[str] = None
    import_style: Optional[str] = None
    supported_services: List[str] = Field(default_factory=list)
    detected_files: List[str] = Field(default_factory=list)


class DependencyInventory(BaseModel):
    """Master repository inventory aggregating all discovered dependencies."""

    repository_id: UUID
    providers: List[Provider] = Field(default_factory=list)
    sdk_information: List[SDKInformation] = Field(default_factory=list)
    http_clients: List[str] = Field(default_factory=list)
    environment_variables: List[str] = Field(default_factory=list)
    generated_at: datetime = Field(default_factory=datetime.utcnow)

    @field_validator("providers")
    @classmethod
    def validate_unique_providers(cls, v: List[Provider]) -> List[Provider]:
        """Validate that providers do not contain duplicates by ID."""
        seen_ids = set()
        for provider in v:
            if provider.provider_id in seen_ids:
                raise ValueError(
                    f"duplicate provider ID detected: {provider.provider_id}"
                )
            seen_ids.add(provider.provider_id)
        return v
