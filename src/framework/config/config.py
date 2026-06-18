"""Configuration parser and loader class using Pydantic.

Reads configurations from framework.yaml and environment variables.
"""

import os
import yaml
from typing import List, Optional
from pydantic import BaseModel, Field, field_validator
from framework.utils.logging import setup_logger

logger = setup_logger(__name__)


class LoggingConfig(BaseModel):
    """Configuration options for framework logging."""

    level: str = "INFO"
    success_pattern: str = "[COST][SUCCESS]"
    failure_pattern: str = "[COST][FAILED]"


class InstrumentationConfig(BaseModel):
    """Configuration options for code instrumentation settings."""

    function: str = "record_event"
    timer_variable: str = "start_time"


class ScannerConfig(BaseModel):
    """Configuration options for repository scanner."""

    default_ignored_paths: List[str] = Field(
        default_factory=lambda: [
            "venv",
            ".git",
            "node_modules",
            "__pycache__",
            "build",
            "dist",
            "tests",
            "migrations",
        ]
    )


class LLMConfig(BaseModel):
    """Configuration options for language model calls."""

    provider: str = "claude"
    model: str = "claude-3-5-sonnet-20241022"
    confidence_threshold: float = 0.90
    semantic_cache_enabled: bool = True
    max_tokens: int = 2048
    timeout_seconds: int = 30
    max_retries: int = 3
    chunk_strategy: str = "WithHelpers"
    max_chunk_tokens: int = 3000

    @field_validator("confidence_threshold")
    @classmethod
    def validate_confidence(cls, v: float) -> float:
        """Validate that confidence threshold is between 0 and 1."""
        if not (0.0 <= v <= 1.0):
            raise ValueError("confidence_threshold must be between 0.0 and 1.0")
        return v


class CacheConfig(BaseModel):
    """Configuration options for the cache layer."""

    enabled: bool = True
    cache_dir: str = ".governance/cache"
    invalidation_policy: str = "ON_CHANGE"
    semantic_cache_ttl_days: int = 30


class ConfidenceConfig(BaseModel):
    """Confidence thresholds governing when LLM fallback is triggered."""

    feature_name_threshold: float = 0.85
    use_case_threshold: float = 0.80
    provider_threshold: float = 0.95
    llm_fallback_enabled: bool = True


class LLMClientConfig(BaseModel):
    """Configuration options for the LLM client middleware."""

    failover_provider: Optional[str] = None
    rate_limit_rpm: int = 60
    max_retries: int = 3
    retry_backoff_factor: float = 2.0


class PluginConfig(BaseModel):
    """Configuration options for compliance plugins."""

    plugins_dir: str = "src/framework/plugins"
    active_plugins: List[str] = Field(default_factory=list)


class FrameworkConfig(BaseModel):
    """Master configuration class representing configurations from framework.yaml."""

    logging: LoggingConfig = Field(default_factory=LoggingConfig)
    instrumentation: InstrumentationConfig = Field(
        default_factory=InstrumentationConfig
    )
    service_types: List[str] = Field(
        default_factory=lambda: ["LLM", "STT", "TTS", "API"]
    )
    scanner: ScannerConfig = Field(default_factory=ScannerConfig)
    llm: LLMConfig = Field(default_factory=LLMConfig)
    cache: CacheConfig = Field(default_factory=CacheConfig)
    confidence: ConfidenceConfig = Field(default_factory=ConfidenceConfig)
    llm_client: LLMClientConfig = Field(default_factory=LLMClientConfig)
    plugins: PluginConfig = Field(default_factory=PluginConfig)

    @classmethod
    def load_from_yaml(cls, yaml_path: str) -> "FrameworkConfig":
        """Load configuration from a YAML file.

        Args:
            yaml_path: Path to the YAML configuration file.

        Returns:
            A FrameworkConfig instance.
        """
        logger.info("Loading configuration from: %s", yaml_path)
        if not os.path.exists(yaml_path):
            logger.warning(
                "Configuration file not found, loading default config values"
            )
            return cls()

        try:
            with open(yaml_path, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f) or {}
            return cls(**data)
        except Exception as e:
            logger.error(
                "Failed to load YAML configuration: %s. Using default settings.", str(e)
            )
            return cls()
