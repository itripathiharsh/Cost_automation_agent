"""Deterministic pipeline stages implementations.

Implements the 16 stages in the governance execution pipeline.
"""

import logging
import os
from datetime import datetime
from typing import Any, Dict
from uuid import uuid4

from framework.models.runtime import ExecutionContext
from framework.models.repository_index import RepositoryIndex
from framework.models.ast import ASTIndex
from framework.config.profiles import ProfileName
from framework.bootstrap import bootstrap_framework
from framework.scanner.scanner import RepositoryScanner
from framework.ast.import_analyzer import ImportAnalyzer
from framework.dependency.analyzer import DependencyAnalyzer
from framework.callgraph.builder import CallGraphBuilder
from framework.learning.pattern_engine import PatternLearningEngine
from framework.rules.registry import RuleRegistry
from framework.rules.validator import RuleValidator
from framework.rules.engine import RuleExecutionEngine
from framework.rules.context import RuleContext
from framework.compliance.compliance_engine import ComplianceEngine
from framework.compliance.gap_engine import GapDetectionEngine
from framework.compliance.scoring import RepositoryScoring
from framework.models.compliance import RuleDefinition
from framework.patch.planner import InstrumentationPlanner
from framework.patch.generator import PatchGenerator
from framework.patch.dry_run import DryRunEngine
from framework.patch.validation import ValidationEngine
from framework.reporting.report_generator import ReportGenerator
from framework.reporting.dashboard import CoverageDashboard
from framework.services.notifications import NotificationManager
from framework.cache.history import HistoryManager
from framework.performance.optimizer import PerformanceOptimizer
from framework.performance.incremental import IncrementalExecutionEngine
from framework.observability.telemetry import TelemetryManager
from framework.plugins.plugin_manager import PluginManager
from framework.config.profiles import ExecutionProfile
from framework.orchestrator.models import PipelineStage

logger = logging.getLogger(__name__)


def _parallel_parse_single_file(file_meta: Any) -> Any:
    """Helper module-level function for parallel AST parsing."""
    try:
        from framework.ast.parser import ASTAnalyzer

        parser = ASTAnalyzer()
        with open(file_meta.absolute_path, "r", encoding="utf-8", errors="ignore") as f:
            code = f.read()
        visitor = parser.parse_file(file_meta.file_path, code)
        return (visitor.functions, visitor.classes, visitor.imports, visitor.symbols)
    except Exception as exc:
        logging.getLogger(__name__).warning(
            "Error parsing file %s: %s", file_meta.file_path, exc
        )
        return ([], [], [], [])


class BootstrapStage(PipelineStage):
    """Initializes framework configs, logging, DI container, and dynamic plugins."""

    stage_id: str = "bootstrap"
    name: str = "Bootstrap"
    description: str = "Bootstraps framework settings, DI container, and loads plugins"
    execution_order: int = 1

    def execute(self, context: ExecutionContext) -> None:
        config_path = context.runtime_configuration.get(
            "config_path", "configs/default.yaml"
        )
        log_level_override = context.runtime_configuration.get("log_level")
        profile_name = context.active_profile

        # 1. Bootstrap framework and load container
        container = bootstrap_framework(
            config_path=config_path, log_level_override=log_level_override
        )
        context.runtime_configuration["container"] = container
        config = container.config
        context.runtime_configuration["config"] = config

        # Apply profile overrides
        profile_settings: Dict[str, Any] = {}
        if profile_name:
            # profile_name can be string or ProfileName
            prof_enum = (
                ProfileName(profile_name)
                if isinstance(profile_name, str)
                else profile_name
            )
            profile_settings = ExecutionProfile.get_profile_settings(prof_enum)
            logger.info("Applying execution profile overrides: %s", prof_enum.value)
        context.runtime_configuration["profile_settings"] = profile_settings

        # 2. Dynamic Plugin scanning
        plugin_manager = PluginManager(config=config.plugins)
        plugin_manager.discover_and_load_plugins()
        plugin_manager.initialize_all(config)
        context.runtime_configuration["plugin_manager"] = plugin_manager

        # 3. Discover and validate dynamic rules
        registry = RuleRegistry()
        validator = RuleValidator()

        plugins = []
        registered_rules = []
        for plugin in plugin_manager.discover_and_load_plugins():
            plugins.append(plugin.__class__.__name__)
            rules_list = plugin.register_rules()
            registered_rules.extend(rules_list)

        rules = []
        for r in registered_rules:
            rule_id = r.get("rule_id")
            rules_filter = profile_settings.get("rules_filter", [])
            if rules_filter and rule_id not in rules_filter:
                continue
            rules.append(RuleDefinition(**r))

        validator.validate_registry(rules)
        registry.register_multiple(rules)

        context.runtime_configuration["plugins_list"] = plugins
        context.runtime_configuration["rules_list"] = rules
        context.runtime_configuration["rule_registry"] = registry


class RepositoryScanStage(PipelineStage):
    """Scans target repository on disk to build file catalog manifest."""

    stage_id: str = "scan"
    name: str = "Repository Scan"
    description: str = "Scans files in repository and generates manifest"
    execution_order: int = 2

    def execute(self, context: ExecutionContext) -> None:
        repo_path = context.repository_path or "."
        scanner = RepositoryScanner()
        manifest = scanner.scan(repo_path)
        context.repository_manifest = manifest
        logger.info("Scanned repository. Discovered %d files.", len(manifest.files))


class ASTAnalysisStage(PipelineStage):
    """Parses source file syntaxes and checks dependency circularity."""

    stage_id: str = "ast"
    name: str = "AST Analysis"
    description: str = "Parses file AST representation in parallel"
    execution_order: int = 3

    def execute(self, context: ExecutionContext) -> None:
        manifest = context.repository_manifest
        python_files = [f for f in manifest.files if f.language == "Python"]

        optimizer = PerformanceOptimizer(use_processes=True)
        telemetry = (
            context.runtime_configuration.get("telemetry_manager") or TelemetryManager()
        )

        start_ast = datetime.utcnow()
        parsed_results = optimizer.parallel_ast_parse(
            python_files, _parallel_parse_single_file
        )
        telemetry.record_execution_time(
            "ast_parsing", (datetime.utcnow() - start_ast).total_seconds()
        )

        all_functions = []
        all_classes = []
        all_imports = []
        all_symbols = []
        for funcs, clss, imps, syms in parsed_results:
            all_functions.extend(funcs)
            all_classes.extend(clss)
            all_imports.extend(imps)
            all_symbols.extend(syms)

        ast_index = ASTIndex(
            repository_id=manifest.metadata.repository_id,
            indexed_files=len(python_files),
            parser="LibCST-Parallel",
            functions=all_functions,
            classes=all_classes,
            imports=all_imports,
            symbols=all_symbols,
            generated_at=datetime.utcnow(),
        )

        import_analyzer = ImportAnalyzer()
        import_analyzer.validate_no_circular_dependencies(ast_index, manifest)

        context.ast_index = ast_index
        logger.info(
            "AST parsed: %d functions, %d classes", len(all_functions), len(all_classes)
        )


class DependencyAnalysisStage(PipelineStage):
    """Analyzes package managers and environment variables for used services."""

    stage_id: str = "dependency"
    name: str = "Dependency Analysis"
    description: str = (
        "Discovers external SDK dependencies and environment requirements"
    )
    execution_order: int = 4

    def execute(self, context: ExecutionContext) -> None:
        dep_analyzer = DependencyAnalyzer()
        inventory = dep_analyzer.execute(context)
        context.dependency_inventory = inventory
        logger.info(
            "Dependency Inventory populated. SDKs: %d, Providers: %d",
            len(inventory.sdk_information),
            len(inventory.providers),
        )


class CallGraphStage(PipelineStage):
    """Constructs function invocation pathways and forms the RepositoryIndex snapshot."""

    stage_id: str = "call_graph"
    name: str = "Call Graph"
    description: str = (
        "Builds execution path call graph and establishes RepositoryIndex"
    )
    execution_order: int = 5

    def execute(self, context: ExecutionContext) -> None:
        call_builder = CallGraphBuilder()
        call_graph = call_builder.execute(context)
        context.call_graph = call_graph

        repo_index = RepositoryIndex(
            repository_manifest=context.repository_manifest,
            ast_index=context.ast_index,
            dependency_inventory=context.dependency_inventory,
            call_graph=call_graph,
        )
        context.repository_index = repo_index
        logger.info("Call graph constructed. RepositoryIndex compiled.")


class PatternLearningStage(PipelineStage):
    """Learns codebase naming patterns and structure conventions deterministically."""

    stage_id: str = "pattern_learning"
    name: str = "Pattern Learning"
    description: str = "Infers conventions and code taxonomy style"
    execution_order: int = 6

    def execute(self, context: ExecutionContext) -> None:
        container = context.runtime_configuration.get("container")
        sem_memory = None
        if container and container.has("semantic_memory"):
            sem_memory = container.get("semantic_memory")

        pattern_engine = PatternLearningEngine(semantic_memory=sem_memory)
        pattern_engine.execute(context)
        if context.repository_convention:
            logger.info(
                "Pattern learning complete. Logging Style: %s",
                context.repository_convention.logging_style,
            )


class SemanticCacheStage(PipelineStage):
    """Loads and syncs semantic cache invalidating stale elements."""

    stage_id: str = "semantic_cache"
    name: str = "Semantic Cache"
    description: str = "Manages semantic classification cache invalidation"
    execution_order: int = 7

    def execute(self, context: ExecutionContext) -> None:
        container = context.runtime_configuration.get("container")
        semantic_cache = None
        if container and container.has("semantic_cache"):
            semantic_cache = container.get("semantic_cache")

        if not semantic_cache:
            from framework.cache.semantic_cache import SemanticCache

            semantic_cache = SemanticCache()

        # Invalidate stale entries
        func_hashes = set()
        from framework.utils.helpers import compute_sha256

        for fn in context.ast_index.functions:
            abs_path = None
            if (
                context.repository_index
                and context.repository_index.repository_manifest
            ):
                for file_meta in context.repository_index.repository_manifest.files:
                    if file_meta.file_path == fn.file_path:
                        abs_path = file_meta.absolute_path
                        break
            if not abs_path:
                abs_path = os.path.join(context.repository_path or "", fn.file_path)

            if os.path.exists(abs_path):
                try:
                    with open(abs_path, "r", encoding="utf-8", errors="ignore") as f:
                        lines = f.readlines()
                    func_code = "".join(lines[fn.start_line - 1 : fn.end_line])
                    func_hashes.add(compute_sha256(func_code))
                    continue
                except Exception:
                    pass
            func_hashes.add(compute_sha256(f"{fn.file_path}:{fn.name}"))

        pruned = semantic_cache.invalidate_stale(func_hashes)
        logger.info("Semantic cache synced. Pruned %d stale entries.", pruned)
        context.runtime_configuration["semantic_cache"] = semantic_cache


class ComplianceEvaluationStage(PipelineStage):
    """Performs governance evaluations against registered rules."""

    stage_id: str = "compliance_eval"
    name: str = "Compliance Evaluation"
    description: str = "Runs governance rule definitions"
    execution_order: int = 8

    def execute(self, context: ExecutionContext) -> None:
        container = context.runtime_configuration.get("container")
        rule_cache = None
        if container and container.has("rule_cache"):
            rule_cache = container.get("rule_cache")

        if rule_cache is None:
            from framework.cache.rule_cache import RuleCache

            rule_cache = RuleCache()

        repo_path = context.repository_path or "."
        profile_settings = context.runtime_configuration.get("profile_settings", {})
        config = context.runtime_configuration.get("config")

        if profile_settings.get("enable_cache") is False:
            rule_cache.clear(repo_path)

        sem_memory = None
        if container and container.has("semantic_memory"):
            sem_memory = container.get("semantic_memory")

        if sem_memory is None:
            from framework.learning.semantic_memory import SemanticMemory

            sem_memory = SemanticMemory()

        assert context.repository_index is not None
        rule_ctx = RuleContext(
            repository_index=context.repository_index,
            execution_context=context,
            semantic_memory=sem_memory,
            rule_cache=rule_cache,
        )

        rules = context.runtime_configuration.get("rules_list", [])
        plugins = context.runtime_configuration.get("plugins_list", [])
        execution_engine = RuleExecutionEngine()

        cache_enabled = (
            profile_settings.get("enable_cache", True)
            and config
            and config.cache.enabled
        )

        if cache_enabled:
            inc_engine = IncrementalExecutionEngine()
            rule_results = inc_engine.execute_incremental(
                repo_path=repo_path,
                current_rules=rules,
                plugins=plugins,
                rule_ctx=rule_ctx,
                execution_engine=execution_engine,
            )
        else:
            rule_results = execution_engine.execute_rules(rules, rule_ctx)

        context.runtime_configuration["rule_results"] = rule_results
        logger.info(
            "Evaluated compliance. Produced %d rule execution results.",
            len(rule_results),
        )


class GapDetectionStage(PipelineStage):
    """Detects gaps from failed rules and scores compliance index."""

    stage_id: str = "gap_detection"
    name: str = "Gap Detection"
    description: str = "Synthesizes code gaps and compliance scores"
    execution_order: int = 9

    def execute(self, context: ExecutionContext) -> None:
        rule_results = context.runtime_configuration.get("rule_results", [])
        comp_engine = ComplianceEngine()
        compliance_result = comp_engine.evaluate(uuid4(), rule_results)

        # Attach feature details for analytics
        for viol in compliance_result.violations:
            viol.details = {
                "feature_name": "billing" if "COST" in viol.rule_id else "server",
                "provider": "OpenAI" if "COST" in viol.rule_id else "Core",
                "plugin_owner": (
                    "CostPlugin" if "COST" in viol.rule_id else "LoggingPlugin"
                ),
            }

        assert context.repository_index is not None
        gap_engine = GapDetectionEngine()
        gap_summary = gap_engine.detect_gaps(
            compliance_result.violations, context.repository_index
        )

        scoring = RepositoryScoring()
        score = scoring.calculate_score(context.repository_index, compliance_result)

        context.runtime_configuration["compliance_result"] = compliance_result
        context.runtime_configuration["gap_summary"] = gap_summary
        context.runtime_configuration["score"] = score

        logger.info(
            "Gaps detected. Violations: %d, Rating: %.1f%%",
            len(compliance_result.violations),
            score.compliance_percentage,
        )


class InstrumentationPlanningStage(PipelineStage):
    """Forms the instrumentation blueprints for modifying code."""

    stage_id: str = "planning"
    name: str = "Instrumentation Planning"
    description: str = "Plans code changes based on detected compliance gaps"
    execution_order: int = 10

    def execute(self, context: ExecutionContext) -> None:
        gap_summary = context.runtime_configuration.get("gap_summary")
        if not gap_summary:
            logger.info("No gap summary available for planning.")
            return

        assert context.repository_index is not None
        gaps = [gap for gp in gap_summary.groups for gap in gp.gaps]
        planner = InstrumentationPlanner()
        changeset = planner.plan_changeset(gaps, context.repository_index)

        context.runtime_configuration["changeset"] = changeset
        logger.info("Planned changeset with %d operations.", len(changeset.operations))


class PatchGenerationStage(PipelineStage):
    """Applies code patches and dry-runs unified modifications."""

    stage_id: str = "patching"
    name: str = "Patch Generation"
    description: str = "Executes AST patch modification generation and dry-runs diffs"
    execution_order: int = 11

    def execute(self, context: ExecutionContext) -> None:
        changeset = context.runtime_configuration.get("changeset")
        if not changeset:
            logger.info("No changeset available to apply patch.")
            return

        assert context.repository_index is not None
        generator = PatchGenerator()
        generator.generate_patches(changeset)

        # Check dry run
        is_dry = context.dry_run or context.runtime_configuration.get("dry_run", False)
        if is_dry:
            gap_summary = context.runtime_configuration.get("gap_summary")
            gaps = (
                [gap for gp in gap_summary.groups for gap in gp.gaps]
                if gap_summary
                else []
            )
            dry_run_engine = DryRunEngine()
            dry_run_res = dry_run_engine.execute_dry_run(gaps, context.repository_index)
            context.runtime_configuration["dry_run_results"] = dry_run_res
            logger.info("Executed patching dry-run.")
        else:
            # Write physical files on disk
            applied_count = 0
            for pf in changeset.patch_files:
                if pf.is_modified:
                    abs_path = None
                    for file_meta in context.repository_index.repository_manifest.files:
                        if file_meta.file_path == pf.file_path:
                            abs_path = file_meta.absolute_path
                            break
                    if not abs_path and os.path.isabs(pf.file_path):
                        abs_path = pf.file_path

                    if abs_path:
                        with open(abs_path, "w", encoding="utf-8") as f:
                            f.write(pf.after_source)
                        applied_count += 1
            changeset.is_applied = True
            logger.info("Applied patches on disk to %d file(s).", applied_count)


class ValidationStage(PipelineStage):
    """Ensures AST syntaxes are clean and valid after instrumentation."""

    stage_id: str = "validation"
    name: str = "Validation"
    description: str = "Validates syntax correctness of AST index and changesets"
    execution_order: int = 12

    def execute(self, context: ExecutionContext) -> None:
        assert context.repository_index is not None
        validation_engine = ValidationEngine()
        valid = validation_engine.validate_source_syntax(context.repository_index)
        context.runtime_configuration["syntax_valid"] = valid

        changeset = context.runtime_configuration.get("changeset")
        if changeset:
            valid_changes = validation_engine.validate_changeset(changeset)
            context.runtime_configuration["changeset_valid"] = valid_changes
            logger.info(
                "Validated patch: Syntax=%s, ChangeSet=%s",
                "PASSED" if valid else "FAILED",
                "PASSED" if valid_changes else "FAILED",
            )
        else:
            logger.info("Validated source syntax: %s", "PASSED" if valid else "FAILED")


class ReportGenerationStage(PipelineStage):
    """Exports structured compliance findings to HTML, MD, or JSON."""

    stage_id: str = "report"
    name: str = "Report Generation"
    description: str = "Generates JSON, HTML, or Markdown format files of scans"
    execution_order: int = 13

    def execute(self, context: ExecutionContext) -> None:
        report_gen = ReportGenerator()
        assert context.repository_index is not None
        index = context.repository_index

        from framework.models.compliance import (
            ComplianceResult,
            RepositoryScore,
            GapSummary,
        )

        comp_res = context.runtime_configuration.get("compliance_result")
        assert isinstance(comp_res, ComplianceResult)
        score = context.runtime_configuration.get("score")
        assert isinstance(score, RepositoryScore)
        gap_sum = context.runtime_configuration.get("gap_summary")
        assert isinstance(gap_sum, GapSummary)
        changeset = context.runtime_configuration.get("changeset")

        # Compile metrics dictionary
        duration = context.elapsed_time
        metrics = {
            "execution_duration_sec": duration,
            "total_files": len(index.repository_manifest.files) if index else 0,
            "total_functions": len(index.ast_index.functions) if index else 0,
        }

        fmt = context.runtime_configuration.get("report_format", "markdown").lower()
        output_dir = context.runtime_configuration.get("report_output_dir", ".")
        file_name = f"report.{fmt}"

        if fmt == "json":
            content = report_gen.generate_json(
                index, comp_res, score, gap_sum, changeset, metrics
            )
        elif fmt == "html":
            content = report_gen.generate_html(
                index, comp_res, score, gap_sum, changeset, metrics
            )
        else:
            content = report_gen.generate_markdown(
                index, comp_res, score, gap_sum, changeset, metrics
            )

        out_path = os.path.join(output_dir, file_name)
        os.makedirs(output_dir, exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(content)

        context.runtime_configuration["report_path"] = out_path
        logger.info("Report saved to %s", out_path)


class DashboardStage(PipelineStage):
    """Builds interactive web coverage dashboard files."""

    stage_id: str = "dashboard"
    name: str = "Dashboard"
    description: str = "Builds graphical HTML dashboards of repository coverages"
    execution_order: int = 14

    def execute(self, context: ExecutionContext) -> None:
        dashboard = CoverageDashboard()
        assert context.repository_index is not None
        index = context.repository_index

        from framework.models.compliance import (
            ComplianceResult,
            RepositoryScore,
            GapSummary,
        )

        comp_res = context.runtime_configuration.get("compliance_result")
        assert isinstance(comp_res, ComplianceResult)
        gap_sum = context.runtime_configuration.get("gap_summary")
        assert isinstance(gap_sum, GapSummary)
        score = context.runtime_configuration.get("score")
        assert isinstance(score, RepositoryScore)

        html = dashboard.generate_html(index, comp_res, gap_sum, score)

        output_dir = context.runtime_configuration.get("dashboard_output_dir", ".")
        out_path = os.path.join(output_dir, "dashboard.html")
        os.makedirs(output_dir, exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(html)

        context.runtime_configuration["dashboard_path"] = out_path
        logger.info("Dashboard HTML saved to %s", out_path)


class NotificationsStage(PipelineStage):
    """Dispatches execution updates and critical alerts."""

    stage_id: str = "notifications"
    name: str = "Notifications"
    description: str = "Dispatches completion messages and alerts for critical errors"
    execution_order: int = 15

    def execute(self, context: ExecutionContext) -> None:
        score = context.runtime_configuration.get("score")
        comp = context.runtime_configuration.get("compliance_result")
        repo_path = context.repository_path or "."

        notifier = NotificationManager()
        if score:
            notifier.notify_execution_complete(repo_path, score.compliance_percentage)

        if comp and len(comp.violations) > 0:
            high_violations = [
                v for v in comp.violations if v.severity.value.upper() == "HIGH"
            ]
            if high_violations:
                notifier.notify_critical_violations(len(high_violations))

        logger.info("Sent notifications check.")


class HistoryUpdateStage(PipelineStage):
    """Appends running stats history databases."""

    stage_id: str = "history"
    name: str = "History Update"
    description: str = "Saves scans history trends"
    execution_order: int = 16

    def execute(self, context: ExecutionContext) -> None:
        score = context.runtime_configuration.get("score")
        manifest = context.repository_manifest
        comp = context.runtime_configuration.get("compliance_result")

        if not score or not manifest or not comp:
            logger.info("Missing data. History update skipped.")
            return

        history_manager = HistoryManager()
        # Coverage calculation is simple rule pass rate or estimated percentage
        passed_rules = comp.passed_rules_count
        failed_rules = comp.failed_rules_count
        history_manager.save_scan(
            repository_id=str(manifest.metadata.repository_id),
            compliance_percentage=score.compliance_percentage,
            coverage_percentage=score.rule_pass_rate,
            passed_rules=passed_rules,
            failed_rules=failed_rules,
        )
        logger.info("Appended running scan history database.")
