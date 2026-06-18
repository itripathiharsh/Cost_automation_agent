"""Progress Manager for the Framework Orchestrator.

Tracks execution stage timings, updates completion rate, estimates remaining time,
and issues callbacks to interested listeners (like CLI, Dashboard, Web UI).
"""

import logging
import time
from typing import Callable, Dict, List, Optional

logger = logging.getLogger(__name__)

# Progress callback type: (stage_id, percentage_complete, estimated_remaining_seconds)
ProgressCallback = Callable[[str, float, Optional[float]], None]


class ProgressManager:
    """Tracks and reports the orchestrator pipeline's execution progress."""

    def __init__(self) -> None:
        self.stage_timings: Dict[str, float] = {}
        self.current_stage: Optional[str] = None
        self.start_times: Dict[str, float] = {}
        self._callbacks: List[ProgressCallback] = []

    def register_callback(self, callback: ProgressCallback) -> None:
        """Register a callback to receive progress updates.

        Args:
            callback: The callback function.
        """
        self._callbacks.append(callback)

    def start_stage(self, stage_id: str, current_index: int, total_stages: int) -> None:
        """Record start time and notify progress listeners.

        Args:
            stage_id: ID of the starting stage.
            current_index: 0-indexed count of completed stages.
            total_stages: Total number of stages in the execution plan.
        """
        self.current_stage = stage_id
        self.start_times[stage_id] = time.monotonic()

        percentage = (current_index / max(1, total_stages)) * 100.0
        logger.info(
            "Progress: Starting stage '%s' [%.1f%% complete]",
            stage_id,
            percentage,
        )

        for callback in self._callbacks:
            try:
                callback(stage_id, percentage, None)
            except Exception as exc:
                logger.error("Error in progress callback: %s", str(exc))

    def end_stage(self, stage_id: str, current_index: int, total_stages: int) -> None:
        """Record end time, calculate timings, estimate remaining time and notify listeners.

        Args:
            stage_id: ID of the finishing stage.
            current_index: 1-indexed count of completed stages.
            total_stages: Total number of stages in the execution plan.
        """
        start = self.start_times.get(stage_id)
        if start is not None:
            duration = time.monotonic() - start
            self.stage_timings[stage_id] = duration
            logger.info("Progress: Finished stage '%s' in %.3fs", stage_id, duration)
        else:
            duration = 0.0

        percentage = (current_index / max(1, total_stages)) * 100.0

        # Estimate remaining time based on average timings of completed stages
        remaining_stages = total_stages - current_index
        estimated_remaining: Optional[float] = None
        if self.stage_timings and remaining_stages > 0:
            avg_duration = sum(self.stage_timings.values()) / len(self.stage_timings)
            estimated_remaining = avg_duration * remaining_stages

        for callback in self._callbacks:
            try:
                callback(stage_id, percentage, estimated_remaining)
            except Exception as exc:
                logger.error("Error in progress callback: %s", str(exc))
