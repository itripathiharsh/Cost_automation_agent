"""Framework bootstrap and startup layer.

Handles loading configurations, initializing logging, DI container setup,
startup constraint checks, and preparing execution context.
"""

from datetime import datetime
from typing import Optional
from framework.config.config import FrameworkConfig
from framework.services.container import Container
from framework.utils.logging import setup_logger
from framework.types import ExecutionMode, RepositoryType
from framework.models.manifest import (
    RepositoryManifest,
    RepositoryMetadata,
    FileMetadata,
)
from framework.models.ast import ASTIndex
from framework.models.dependency import DependencyInventory
from framework.models.callgraph import CallGraph
from framework.models.runtime import ExecutionContext

logger = setup_logger(__name__)


def bootstrap_framework(
    config_path: str, log_level_override: Optional[str] = None
) -> Container:
    """Bootstraps the framework's configuration, logging, DI container, and validation.

    Args:
        config_path: Path to the YAML configuration file.
        log_level_override: Optional log level override (e.g. DEBUG, INFO).

    Returns:
        The configured DI Container.
    """
    # 1. Load config
    config = FrameworkConfig.load_from_yaml(config_path)

    # 2. Configure logging
    log_level = log_level_override or config.logging.level
    setup_logger("framework", level=log_level)
    logger.info("Framework logging initialized at level: %s", log_level)

    # 3. Initialize DI container
    container = Container(config=config)

    # 4. Validate startup
    if not config.service_types:
        raise ValueError(
            "Startup validation failed: service_types list is empty in configuration"
        )

    logger.info("Framework bootstrap sequence completed successfully")
    return container


def prepare_context(
    repository_name: str,
    repository_path: str,
    mode: ExecutionMode = ExecutionMode.BOOTSTRAP,
    dry_run: bool = False,
) -> ExecutionContext:
    """Prepares an empty or initialized ExecutionContext for a repository scan.

    Args:
        repository_name: Name of the repository.
        repository_path: Path to the repository files.
        mode: The framework execution mode.
        dry_run: Whether to run in preview/dry-run mode.

    Returns:
        An ExecutionContext instance.
    """
    metadata = RepositoryMetadata(
        repository_name=repository_name, current_branch="main"
    )
    placeholder = FileMetadata(
        file_path="placeholder.txt",
        absolute_path=f"{repository_path}/placeholder.txt",
        file_name="placeholder.txt",
        extension=".txt",
        language="Text",
        size_bytes=0,
        content_hash="da39a3ee5e6b4b0d3255bfef95601890afd80709",
        last_modified=datetime.utcnow(),
    )
    manifest = RepositoryManifest(
        repository_name=repository_name,
        repository_path=repository_path,
        repository_type=RepositoryType.LOCAL,
        default_branch="main",
        languages=["Python"],
        metadata=metadata,
        files=[placeholder],
    )
    ast_index = ASTIndex(
        repository_id=metadata.repository_id, indexed_files=0, parser="LibCST"
    )
    dep_inventory = DependencyInventory(repository_id=metadata.repository_id)
    call_graph = CallGraph()

    return ExecutionContext(
        repository_manifest=manifest,
        ast_index=ast_index,
        dependency_inventory=dep_inventory,
        call_graph=call_graph,
        execution_mode=mode,
        dry_run=dry_run,
    )
