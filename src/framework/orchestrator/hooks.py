"""Lifecycle Hooks for the Framework Orchestrator.

Allows custom plugins and internal systems to subscribe to events during execution.
"""

import logging
from typing import Any, Callable, Dict, List

logger = logging.getLogger(__name__)


class LifecycleHooks:
    """Manager for lifecycle hook registrations and event execution.

    Supported hooks:
    - BeforeFrameworkStart: Fired before boot/run begins.
    - BeforeStage: Fired before a pipeline stage starts execution.
    - AfterStage: Fired after a pipeline stage completes execution.
    - BeforeShutdown: Fired before orchestrator begins final cleanup.
    - AfterShutdown: Fired after orchestrator finishes all cleanups.
    - OnFailure: Fired if a stage or the orchestrator encounters a failure.
    - OnSuccess: Fired upon successful end-to-end run.
    """

    def __init__(self) -> None:
        self._listeners: Dict[str, List[Callable[..., Any]]] = {
            "BeforeFrameworkStart": [],
            "BeforeStage": [],
            "AfterStage": [],
            "BeforeShutdown": [],
            "AfterShutdown": [],
            "OnFailure": [],
            "OnSuccess": [],
        }

    def subscribe(self, hook_name: str, callback: Callable[..., Any]) -> None:
        """Register a callback function to be executed when the hook triggers.

        Args:
            hook_name: The target event name (e.g. 'BeforeStage').
            callback: Callable logic function.

        Raises:
            ValueError: If the hook name is invalid.
        """
        if hook_name not in self._listeners:
            raise ValueError(
                f"Unsupported lifecycle hook: '{hook_name}'. "
                f"Choose from: {list(self._listeners.keys())}"
            )
        self._listeners[hook_name].append(callback)
        logger.debug("Subscribed callback to hook: %s", hook_name)

    def trigger(self, hook_name: str, *args: Any, **kwargs: Any) -> None:
        """Execute all registered callbacks for a specific hook.

        Args:
            hook_name: The event hook to fire.
            args: Positional arguments for the callbacks.
            kwargs: Keyword arguments for the callbacks.
        """
        if hook_name not in self._listeners:
            return

        callbacks = self._listeners[hook_name]
        if not callbacks:
            return

        logger.debug(
            "Triggering hook '%s' with %d listener(s)",
            hook_name,
            len(callbacks),
        )
        for callback in callbacks:
            try:
                callback(*args, **kwargs)
            except Exception as exc:
                logger.error(
                    "Error executing callback for hook '%s': %s",
                    hook_name,
                    str(exc),
                    exc_info=True,
                )
