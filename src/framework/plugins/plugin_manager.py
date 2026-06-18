"""PluginManager — dynamic discovery, loading, and management of compliance plugins.

Part of the Governance Engine (Sprint 4).
"""

import importlib
import inspect
import logging
import os
import sys
from typing import Any, Dict, List, Optional, Type
from framework.interfaces.interfaces import Plugin
from framework.config.config import PluginConfig

logger = logging.getLogger(__name__)


class PluginManager:
    """Handles dynamic scanning, version compatibility, initialization, and shutdown of plugins."""

    def __init__(self, config: Optional[PluginConfig] = None) -> None:
        """Initialize PluginManager with target plugin configurations.

        Args:
            config: PluginConfig containing directory and active plugins lists.
        """
        self.config = config or PluginConfig()
        self._loaded_plugins: Dict[str, Plugin] = {}
        logger.debug(
            "PluginManager initialized (dir=%s, active=%s)",
            self.config.plugins_dir,
            self.config.active_plugins,
        )

    def discover_and_load_plugins(self) -> List[Plugin]:
        """Scan the plugins directory and import compliance plugins dynamically.

        Returns:
            List of instantiated Plugin objects.
        """
        plugins_dir = self.config.plugins_dir
        if not os.path.exists(plugins_dir):
            logger.warning("Plugins directory does not exist: %s", plugins_dir)
            return []

        # Ensure directory is on sys.path for relative/absolute imports
        abs_plugins_dir = os.path.abspath(plugins_dir)
        parent_dir = os.path.dirname(abs_plugins_dir)
        if parent_dir not in sys.path:
            sys.path.insert(0, parent_dir)

        plugin_folder_name = os.path.basename(abs_plugins_dir)

        # List all python files in the plugins folder
        for item in os.listdir(abs_plugins_dir):
            if item.startswith("__") or item == "plugin_manager.py":
                continue

            module_name = None
            if item.endswith(".py"):
                module_name = item[:-3]
            elif os.path.isdir(
                os.path.join(abs_plugins_dir, item)
            ) and not item.startswith("."):
                module_name = item

            if module_name:
                try:
                    # Dynamically import the module
                    full_module_path = f"{plugin_folder_name}.{module_name}"
                    module = importlib.import_module(full_module_path)

                    # Scan for Plugin subclasses
                    for name, obj in inspect.getmembers(module, inspect.isclass):
                        if issubclass(obj, Plugin) and obj is not Plugin:
                            plugin_class: Type[Plugin] = obj
                            self._register_plugin_class(plugin_class)
                except Exception as exc:
                    logger.error(
                        "PluginManager: Failed to load plugin module '%s': %s",
                        module_name,
                        exc,
                    )

        # Filter by active_plugins if configured
        active = [p.lower() for p in self.config.active_plugins]
        if active:
            filtered = {}
            for name, plugin in self._loaded_plugins.items():
                if (
                    name.lower() in active
                    or name.lower().replace("plugin", "") in active
                ):
                    filtered[name] = plugin
                else:
                    logger.info(
                        "PluginManager: Plugin '%s' is not in active list. Skipping.",
                        name,
                    )
            self._loaded_plugins = filtered

        return list(self._loaded_plugins.values())

    def initialize_all(self, config: Any) -> None:
        """Initialize all registered plugins.

        Args:
            config: FrameworkConfig or similar global configuration.
        """
        for name, plugin in self._loaded_plugins.items():
            try:
                plugin.initialize(config)
                logger.info("PluginManager: initialized plugin '%s'", name)
            except Exception as exc:
                logger.error(
                    "PluginManager: Failed to initialize plugin '%s': %s", name, exc
                )

    def shutdown_all(self) -> None:
        """Shut down all registered plugins, clearing internal lists."""
        for name, plugin in self._loaded_plugins.items():
            try:
                plugin.shutdown()
                logger.info("PluginManager: shut down plugin '%s'", name)
            except Exception as exc:
                logger.error(
                    "PluginManager: Error shutting down plugin '%s': %s", name, exc
                )
        self._loaded_plugins.clear()

    def get_plugin(self, name: str) -> Optional[Plugin]:
        """Fetch a loaded plugin by its name.

        Args:
            name: Case-insensitive name of the plugin class or module.

        Returns:
            The Plugin instance, or None.
        """
        name_lower = name.lower()
        for k, v in self._loaded_plugins.items():
            if k.lower() == name_lower or k.lower().replace("plugin", "") == name_lower:
                return v
        return None

    def _register_plugin_class(self, plugin_class: Type[Plugin]) -> None:
        """Instantiate and register a plugin class."""
        class_name = plugin_class.__name__
        if class_name not in self._loaded_plugins:
            try:
                instance = plugin_class()
                self._loaded_plugins[class_name] = instance
                logger.info(
                    "PluginManager: Loaded and registered plugin class '%s'", class_name
                )
            except Exception as exc:
                logger.error(
                    "PluginManager: Failed to instantiate plugin '%s': %s",
                    class_name,
                    exc,
                )
