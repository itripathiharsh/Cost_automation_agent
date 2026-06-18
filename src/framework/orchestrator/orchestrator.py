"""FrameworkOrchestrator — Coordinates execution of the Repository Governance Framework.

Serves as the single execution entry point for all governance workflows.
"""

import logging
import os
import time
from typing import Any, Dict, Optional, Set, cast

from framework.models.runtime import ExecutionContext
from framework.bootstrap import prepare_context
from framework.types import ExecutionMode
from framework.utils.recovery import FailureRecoveryManager
from framework.observability.telemetry import TelemetryManager
from framework.performance.memory import MemoryOptimizer
from framework.exceptions import PipelineCancellationError

from framework.orchestrator.models import (
    CancellationToken,
    ExecutionState,
    RetryPolicy,
)
from framework.orchestrator.hooks import LifecycleHooks
from framework.orchestrator.progress import ProgressManager
from framework.orchestrator.registry import PipelineRegistry
from framework.orchestrator.stages import (
    BootstrapStage,
    RepositoryScanStage,
    ASTAnalysisStage,
    DependencyAnalysisStage,
    CallGraphStage,
    PatternLearningStage,
    SemanticCacheStage,
    ComplianceEvaluationStage,
    GapDetectionStage,
    InstrumentationPlanningStage,
    PatchGenerationStage,
    ValidationStage,
    ReportGenerationStage,
    DashboardStage,
    NotificationsStage,
    HistoryUpdateStage,
)

logger = logging.getLogger(__name__)


class FrameworkOrchestrator:
    """Core controller coordinating pipeline execution stages and lifecycle.

    Maintains execution context, handles retries, triggers lifecycle hooks,
    reports progress, emits telemetry, and coordinates failure recovery checkpoint resume.
    """

    def __init__(
        self,
        retry_policy: Optional[RetryPolicy] = None,
        recovery_manager: Optional[FailureRecoveryManager] = None,
        telemetry_manager: Optional[TelemetryManager] = None,
        memory_optimizer: Optional[MemoryOptimizer] = None,
    ) -> None:
        self.state = ExecutionState.NOT_STARTED
        self.registry = PipelineRegistry()
        self.hooks = LifecycleHooks()
        self.progress_manager = ProgressManager()
        self.cancellation_token = CancellationToken()
        self.retry_policy = retry_policy or RetryPolicy()
        self.recovery_manager = recovery_manager or FailureRecoveryManager()
        self.telemetry_manager = telemetry_manager or TelemetryManager()
        self.memory_optimizer = memory_optimizer or MemoryOptimizer()

        self._register_default_stages()

    def _register_default_stages(self) -> None:
        """Register the 16 deterministic pipeline stages."""
        self.registry.register(BootstrapStage())
        self.registry.register(RepositoryScanStage())
        self.registry.register(ASTAnalysisStage())
        self.registry.register(DependencyAnalysisStage())
        self.registry.register(CallGraphStage())
        self.registry.register(PatternLearningStage())
        self.registry.register(SemanticCacheStage())
        self.registry.register(ComplianceEvaluationStage())
        self.registry.register(GapDetectionStage())
        self.registry.register(InstrumentationPlanningStage())
        self.registry.register(PatchGenerationStage())
        self.registry.register(ValidationStage())
        self.registry.register(ReportGenerationStage())
        self.registry.register(DashboardStage())
        self.registry.register(NotificationsStage())
        self.registry.register(HistoryUpdateStage())

    def run(
        self,
        repo_path: str,
        config_path: str,
        profile: Optional[Any] = None,
        dry_run: bool = False,
        mode: ExecutionMode = ExecutionMode.AUDIT,
        target_stages: Optional[Set[str]] = None,
        runtime_config: Optional[Dict[str, Any]] = None,
    ) -> ExecutionContext:
        """Execute the pipeline stages sequentially conforming to dependencies.

        Handles resumable execution, retries, and cancellation checks.

        Args:
            repo_path: Root target repository location.
            config_path: Config file YAML location.
            profile: Configuration preset profile.
            dry_run: In-memory preview dry run mode.
            mode: Mode of framework execution (e.g. Audit, Patch).
            target_stages: Set of stage IDs to execute (runs all enabled if None).
            runtime_config: Additional parameters to pass to execution stages.

        Returns:
            The final ExecutionContext after running the pipeline.
        """
        start_time = time.monotonic()
        self.state = ExecutionState.INITIALIZING
        self.hooks.trigger("BeforeFrameworkStart")

        # Load ordered stages
        all_stages = self.registry.get_ordered_stages()
        stages_to_run = []
        for stage in all_stages:
            if target_stages is None or stage.stage_id in target_stages:
                stages_to_run.append(stage)

        if not stages_to_run:
            logger.warning("No stages scheduled for execution.")
            self.state = ExecutionState.COMPLETED
            return prepare_context("empty", repo_path)

        # Check for resumable checkpoints
        context = None
        start_index = 0
        for i in range(len(stages_to_run) - 1, -1, -1):
            stage = stages_to_run[i]
            checkpoint_data = self.recovery_manager.load_checkpoint(
                repo_path, stage.stage_id
            )
            if checkpoint_data:
                if isinstance(checkpoint_data, ExecutionContext):
                    context = checkpoint_data
                    start_index = i + 1
                    logger.info(
                        "Resuming pipeline from checkpoint of completed stage: %s",
                        stage.stage_id,
                    )
                    break

        if context is None:
            # Create fresh context
            repo_name = os.path.basename(os.path.abspath(repo_path))
            context = prepare_context(repo_name, repo_path, mode, dry_run)
            context.repository_path = repo_path
            if profile is not None:
                context.active_profile = (
                    profile.value if hasattr(profile, "value") else profile
                )
            else:
                context.active_profile = None
            context.dry_run = dry_run
            context.execution_mode = mode
            context.cancellation_token = self.cancellation_token

            # Setup runtime config
            context.runtime_configuration.update(
                {
                    "config_path": config_path,
                    "telemetry_manager": self.telemetry_manager,
                    "memory_optimizer": self.memory_optimizer,
                    "dry_run": dry_run,
                }
            )

        if runtime_config:
            context.runtime_configuration.update(runtime_config)

        self.state = ExecutionState.RUNNING

        total_stages = len(stages_to_run)

        # Execute stages sequentially
        for idx in range(start_index, total_stages):
            stage = stages_to_run[idx]

            # Cancellation Check
            if self.cancellation_token.is_cancelled():
                self.state = ExecutionState.CANCELLED
                raise PipelineCancellationError("Orchestrator pipeline cancelled.")

            self.hooks.trigger("BeforeStage", stage.stage_id, context)
            self.progress_manager.start_stage(stage.stage_id, idx, total_stages)

            # Record telemetry
            self.telemetry_manager.record_memory_usage(
                self.memory_optimizer.get_memory_usage()
            )

            attempt = 1
            while True:
                try:
                    if self.cancellation_token.is_cancelled():
                        raise PipelineCancellationError(
                            "Orchestrator pipeline cancelled."
                        )

                    stage.initialize(context)

                    if self.cancellation_token.is_cancelled():
                        raise PipelineCancellationError(
                            "Orchestrator pipeline cancelled."
                        )

                    stage.execute(context)

                    if self.cancellation_token.is_cancelled():
                        raise PipelineCancellationError(
                            "Orchestrator pipeline cancelled."
                        )

                    stage.cleanup(context)
                    break
                except Exception as exc:
                    self.telemetry_manager.record_error(stage.stage_id, str(exc))
                    if self.retry_policy.should_retry(exc, attempt):
                        logger.warning(
                            "Stage '%s' failed (attempt %d). Retrying...",
                            stage.stage_id,
                            attempt,
                        )
                        self.hooks.trigger("OnFailure", stage.stage_id, exc, context)
                        attempt += 1
                        time.sleep(self.retry_policy.backoff_factor**attempt)
                    else:
                        self.hooks.trigger("OnFailure", stage.stage_id, exc, context)
                        context.failed_stages.append(stage.stage_id)
                        self.state = ExecutionState.FAILED
                        # Save failed stage checkpoint for debugging/resume
                        self.recovery_manager.save_checkpoint(
                            repo_path, f"{stage.stage_id}_failed", context
                        )
                        if self.retry_policy.abort_on_failure:
                            raise exc
                        break

            if (
                self.state == ExecutionState.FAILED
                and self.retry_policy.abort_on_failure
            ):
                break

            # Mark complete
            context.current_stage = stage.stage_id
            if stage.stage_id not in context.completed_stages:
                context.completed_stages.append(stage.stage_id)

            # Save recovery checkpoint
            self.recovery_manager.save_checkpoint(repo_path, stage.stage_id, context)

            # Record elapsed stage timings
            context.elapsed_time = time.monotonic() - start_time
            self.progress_manager.end_stage(stage.stage_id, idx + 1, total_stages)
            self.hooks.trigger("AfterStage", stage.stage_id, context)

        if self.state == ExecutionState.RUNNING:
            self.state = ExecutionState.COMPLETED
            self.hooks.trigger("OnSuccess", context)
            # Clear checkpoints on successful pipeline completion
            self.recovery_manager.clear_checkpoints(repo_path)

        self.hooks.trigger("BeforeShutdown", context)
        self.hooks.trigger("AfterShutdown", context)

        return context

    def _convert_context_to_dict(self, context: ExecutionContext) -> Dict[str, Any]:
        """Convert ExecutionContext fields to a backward-compatible pipeline output dictionary."""
        rules = context.runtime_configuration.get("rules_list", [])
        plugins = context.runtime_configuration.get("plugins_list", [])
        score = context.runtime_configuration.get("score")
        gap_summary = context.runtime_configuration.get("gap_summary")
        compliance_result = context.runtime_configuration.get("compliance_result")

        return {
            "index": context.repository_index,
            "compliance_result": compliance_result,
            "gap_summary": gap_summary,
            "score": score,
            "plugins": plugins,
            "rules": rules,
            "metrics": {
                "execution_duration_sec": context.elapsed_time,
                "total_files": (
                    len(context.repository_index.repository_manifest.files)
                    if context.repository_index
                    else 0
                ),
                "total_functions": (
                    len(context.repository_index.ast_index.functions)
                    if context.repository_index
                    else 0
                ),
            },
        }

    # ------------------------------------------------------------------
    # Public APIs
    # ------------------------------------------------------------------

    def run_scan(
        self, repo_path: str, config_path: str, profile: Optional[Any] = None
    ) -> Dict[str, Any]:
        """Run scanning, compliance evaluation, notifications, and history updates."""
        target_stages = {
            "bootstrap",
            "scan",
            "ast",
            "dependency",
            "call_graph",
            "pattern_learning",
            "semantic_cache",
            "compliance_eval",
            "gap_detection",
            "notifications",
            "history",
        }
        context = self.run(
            repo_path=repo_path,
            config_path=config_path,
            profile=profile,
            mode=ExecutionMode.AUDIT,
            target_stages=target_stages,
        )
        return self._convert_context_to_dict(context)

    def run_validate(self, repo_path: str, config_path: str) -> bool:
        """Verify repository syntax correctness and rule registry validations."""
        target_stages = {
            "bootstrap",
            "scan",
            "ast",
            "dependency",
            "call_graph",
            "pattern_learning",
            "semantic_cache",
            "compliance_eval",
            "gap_detection",
            "validation",
        }
        context = self.run(
            repo_path=repo_path,
            config_path=config_path,
            mode=ExecutionMode.AUDIT,
            target_stages=target_stages,
        )
        return bool(context.runtime_configuration.get("syntax_valid", False))

    def run_plan(self, repo_path: str, config_path: str) -> Any:
        """Run scanning and build Gap changeset suggestion modifications."""
        target_stages = {
            "bootstrap",
            "scan",
            "ast",
            "dependency",
            "call_graph",
            "pattern_learning",
            "semantic_cache",
            "compliance_eval",
            "gap_detection",
            "planning",
        }
        context = self.run(
            repo_path=repo_path,
            config_path=config_path,
            mode=ExecutionMode.AUDIT,
            target_stages=target_stages,
        )
        return context.runtime_configuration.get("changeset")

    def run_patch(self, repo_path: str, config_path: str) -> Any:
        """Execute modifications generation and write modifications directly on disk."""
        target_stages = {
            "bootstrap",
            "scan",
            "ast",
            "dependency",
            "call_graph",
            "pattern_learning",
            "semantic_cache",
            "compliance_eval",
            "gap_detection",
            "planning",
            "patching",
            "validation",
        }
        context = self.run(
            repo_path=repo_path,
            config_path=config_path,
            mode=ExecutionMode.AUDIT,
            dry_run=False,
            target_stages=target_stages,
        )
        return context.runtime_configuration.get("changeset")

    def run_dry_run(self, repo_path: str, config_path: str) -> Dict[str, Any]:
        """Compute modifications generation in-memory and return Git diff string results."""
        target_stages = {
            "bootstrap",
            "scan",
            "ast",
            "dependency",
            "call_graph",
            "pattern_learning",
            "semantic_cache",
            "compliance_eval",
            "gap_detection",
            "planning",
            "patching",
        }
        context = self.run(
            repo_path=repo_path,
            config_path=config_path,
            mode=ExecutionMode.AUDIT,
            dry_run=True,
            target_stages=target_stages,
        )
        res = context.runtime_configuration.get(
            "dry_run_results", {"diff": "", "validation_status": "FAILED"}
        )
        return cast(Dict[str, Any], res)

    def run_report(
        self,
        repo_path: str,
        config_path: str,
        format: str = "markdown",
        output_dir: str = ".",
    ) -> str:
        """Run scanned workflows and compile report formats saved to disk."""
        target_stages = {
            "bootstrap",
            "scan",
            "ast",
            "dependency",
            "call_graph",
            "pattern_learning",
            "semantic_cache",
            "compliance_eval",
            "gap_detection",
            "planning",
            "report",
        }
        runtime_config = {
            "report_format": format,
            "report_output_dir": output_dir,
        }
        context = self.run(
            repo_path=repo_path,
            config_path=config_path,
            mode=ExecutionMode.AUDIT,
            target_stages=target_stages,
            runtime_config=runtime_config,
        )
        return str(context.runtime_configuration.get("report_path", ""))

    def run_dashboard(
        self, repo_path: str, config_path: str, output_dir: str = "."
    ) -> str:
        """Compile and generate coverage HTML dashboards saved to disk."""
        target_stages = {
            "bootstrap",
            "scan",
            "ast",
            "dependency",
            "call_graph",
            "pattern_learning",
            "semantic_cache",
            "compliance_eval",
            "gap_detection",
            "dashboard",
        }
        runtime_config = {
            "dashboard_output_dir": output_dir,
        }
        context = self.run(
            repo_path=repo_path,
            config_path=config_path,
            mode=ExecutionMode.AUDIT,
            target_stages=target_stages,
            runtime_config=runtime_config,
        )
        return str(context.runtime_configuration.get("dashboard_path", ""))

    def run_full_pipeline(
        self,
        repo_path: str,
        config_path: str,
        profile: Optional[Any] = None,
        dry_run: bool = False,
    ) -> ExecutionContext:
        """Run all 16 pipeline stages sequentially."""
        return self.run(
            repo_path=repo_path,
            config_path=config_path,
            profile=profile,
            dry_run=dry_run,
            mode=ExecutionMode.AUDIT,
        )
