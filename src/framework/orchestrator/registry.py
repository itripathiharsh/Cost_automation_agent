"""Pipeline Registry for the Framework Orchestrator.

Manages pipeline stage registrations, checks stage dependencies, and determines
the correct execution order (topological sort).
"""

import logging
from typing import Dict, List
from framework.orchestrator.models import PipelineStage

logger = logging.getLogger(__name__)


class PipelineRegistry:
    """Registry for registering and sorting execution stages."""

    def __init__(self) -> None:
        self._stages: Dict[str, PipelineStage] = {}

    def register(self, stage: PipelineStage) -> None:
        """Register a pipeline stage.

        Args:
            stage: The PipelineStage instance to register.

        Raises:
            ValueError: If a stage with the same ID already exists.
        """
        if stage.stage_id in self._stages:
            raise ValueError(f"Stage '{stage.stage_id}' is already registered.")
        self._stages[stage.stage_id] = stage
        logger.debug(
            "Registered stage: %s (order=%d)",
            stage.stage_id,
            stage.execution_order,
        )

    def get_stage(self, stage_id: str) -> PipelineStage:
        """Retrieve a registered stage by its ID.

        Args:
            stage_id: The stage ID.

        Returns:
            The matching PipelineStage.

        Raises:
            KeyError: If stage ID is not found.
        """
        return self._stages[stage_id]

    def clear(self) -> None:
        """Clear all registered stages."""
        self._stages.clear()

    def get_ordered_stages(self) -> List[PipelineStage]:
        """Resolves dependencies and execution order using a topological sort.

        Falls back to execution_order sorting for stages with equal/no dependency constraints.

        Returns:
            Ordered list of enabled PipelineStage objects.
        """
        # We only consider enabled stages for execution
        active_stages = {
            sid: stage for sid, stage in self._stages.items() if stage.enabled
        }

        # Setup graph for topological sort
        adj: Dict[str, List[str]] = {sid: [] for sid in active_stages}
        in_degree: Dict[str, int] = {sid: 0 for sid in active_stages}

        for sid, stage in active_stages.items():
            for dep in stage.dependencies:
                if dep in active_stages:
                    # dep must execute before sid (dep -> sid)
                    adj[dep].append(sid)
                    in_degree[sid] += 1
                else:
                    logger.warning(
                        "Stage '%s' specifies dependency '%s' which is not present or enabled.",
                        sid,
                        dep,
                    )

        # Topological sorting (Kahn's algorithm)
        # To make it deterministic and honor execution_order,
        # we will use sorting at each selection step.
        zero_in_degree = [sid for sid, degree in in_degree.items() if degree == 0]

        ordered_ids: List[str] = []
        while zero_in_degree:
            # Sort by execution_order to ensure we prioritize order when independent
            zero_in_degree.sort(key=lambda x: active_stages[x].execution_order)
            curr = zero_in_degree.pop(0)
            ordered_ids.append(curr)

            for neighbor in adj[curr]:
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    zero_in_degree.append(neighbor)

        # Detect cycle
        if len(ordered_ids) != len(active_stages):
            raise ValueError("Circular dependencies detected among pipeline stages!")

        return [active_stages[sid] for sid in ordered_ids]
