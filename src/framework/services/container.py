"""Dependency Injection Container (Phase 12).

Serves as the single registry wiring configurations, cache systems, and component services.
"""

from typing import Any, Dict, Optional
from framework.config.config import FrameworkConfig
from framework.utils.logging import setup_logger

logger = setup_logger(__name__)


class Container:
    """Dependency Injection Container mapping core objects and services."""

    def __init__(self, config: Optional[FrameworkConfig] = None) -> None:
        """Initialize container with a framework config.

        Args:
            config: An optional FrameworkConfig instance.
        """
        self._config: FrameworkConfig = config or FrameworkConfig()
        self._services: Dict[str, Any] = {}
        logger.info("DI Container initialized successfully")

    @property
    def config(self) -> FrameworkConfig:
        """Get the loaded FrameworkConfig.

        Returns:
            The FrameworkConfig instance.
        """
        return self._config

    def register(self, name: str, service: Any) -> None:
        """Register a service with the container.

        Args:
            name: The service name identifier.
            service: The service instance to wire.
        """
        logger.debug("Registering service: %s", name)
        self._services[name] = service

    def get(self, name: str) -> Any:
        """Retrieve a service from the container.

        Args:
            name: The service name identifier.

        Returns:
            The service instance.

        Raises:
            KeyError: If service is not registered in the container.
        """
        if name not in self._services:
            logger.error("Service not found in DI container: %s", name)
            raise KeyError(f"Service '{name}' is not registered in the DI Container.")
        return self._services[name]

    def has(self, name: str) -> bool:
        """Check if a service is registered.

        Args:
            name: The service name identifier.

        Returns:
            True if registered, False otherwise.
        """
        return name in self._services
