"""Benchmark suite runner to measure scanning, parsing, rule matching, report formatting speed and resource usage.

Part of Sprint 7 - Benchmark Suite.
"""

import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import os

from framework.bootstrap import bootstrap_framework
from framework.scanner.scanner import RepositoryScanner
from framework.ast.parser import ASTAnalyzer
from framework.dependency.analyzer import DependencyAnalyzer
from framework.callgraph.builder import CallGraphBuilder
from framework.models.runtime import ExecutionContext
from framework.types import ExecutionMode
from framework.models.repository_index import RepositoryIndex
from framework.rules.engine import RuleExecutionEngine
from framework.rules.context import RuleContext
from framework.models.compliance import RuleDefinition
from framework.compliance.compliance_engine import ComplianceEngine
from framework.compliance.gap_engine import GapDetectionEngine
from framework.compliance.scoring import RepositoryScoring
from framework.patch.planner import InstrumentationPlanner
from framework.reporting.report_generator import ReportGenerator
from framework.reporting.dashboard import CoverageDashboard
from framework.performance.memory import MemoryOptimizer
from framework.utils.logging import setup_logger

logger = setup_logger(__name__)


class BenchmarkRunner:
    """Orchestrates speed and memory benchmarks on individual pipeline modules and generates summary reports."""

    def __init__(self, config_path: Optional[str] = None) -> None:
        """Initialize BenchmarkRunner.

        Args:
            config_path: Path to configurations.
        """
        from framework.utils.helpers import DEFAULT_CONFIG_PATH

        self.config_path = config_path or DEFAULT_CONFIG_PATH
        self.container = bootstrap_framework(config_path=self.config_path)
        self.memory_opt = MemoryOptimizer()

    def run_all_benchmarks(
        self, repo_path: str, output_path: Optional[str] = None
    ) -> Dict[str, Any]:
        """Runs the complete suite of scanning, parsing, compliance, planning, and reporting benchmarks.

        Args:
            repo_path: Directory path of the target repository to benchmark.
            output_path: Optional file path to export the markdown benchmark report.

        Returns:
            Dictionary containing the run times and memory profiles for each module.
        """
        logger.info("Starting performance benchmarking suite on repo: %s", repo_path)

        results: Dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "repository": os.path.basename(os.path.abspath(repo_path)),
            "system_memory_limit_mb": self.memory_opt.memory_limit_mb,
            "metrics": {},
        }

        # Warm up garbage collector
        self.memory_opt.cleanup()
        initial_memory = self.memory_opt.get_memory_usage()

        # 1. Benchmark: Repository Scanning
        start_time = time.perf_counter()
        scanner = RepositoryScanner(config=self.container.config)
        manifest = scanner.scan(repo_path)
        scan_duration = time.perf_counter() - start_time
        scan_memory = self.memory_opt.get_memory_usage() - initial_memory

        results["metrics"]["scan"] = {
            "duration_seconds": scan_duration,
            "memory_delta_mb": scan_memory,
            "total_files": len(manifest.files),
        }

        # 2. Benchmark: AST Parsing
        start_time = time.perf_counter()
        parser = ASTAnalyzer()
        ast_index = parser.parse_repository(manifest)
        ast_duration = time.perf_counter() - start_time
        ast_memory = self.memory_opt.get_memory_usage() - initial_memory

        results["metrics"]["ast_parsing"] = {
            "duration_seconds": ast_duration,
            "memory_delta_mb": ast_memory,
            "indexed_python_files": ast_index.indexed_files,
            "total_classes": len(ast_index.classes),
            "total_functions": len(ast_index.functions),
        }

        # 3. Benchmark: Dependency Analysis & Call Graph
        start_time = time.perf_counter()
        from framework.models.dependency import DependencyInventory
        from framework.models.callgraph import CallGraph

        exec_ctx = ExecutionContext(
            repository_manifest=manifest,
            ast_index=ast_index,
            dependency_inventory=DependencyInventory(
                repository_id=manifest.metadata.repository_id
            ),
            call_graph=CallGraph(),
            execution_mode=ExecutionMode.AUDIT,
        )

        dep_analyzer = DependencyAnalyzer()
        dep_inventory = dep_analyzer.execute(exec_ctx)
        exec_ctx.dependency_inventory = dep_inventory

        call_builder = CallGraphBuilder()
        call_graph = call_builder.execute(exec_ctx)
        exec_ctx.call_graph = call_graph

        dependency_duration = time.perf_counter() - start_time

        repo_index = RepositoryIndex(
            repository_manifest=manifest,
            ast_index=ast_index,
            dependency_inventory=dep_inventory,
            call_graph=call_graph,
        )

        results["metrics"]["dependencies_and_callgraph"] = {
            "duration_seconds": dependency_duration,
            "total_dependencies": len(dep_inventory.sdk_information),
            "callgraph_nodes": len(call_graph.nodes),
        }

        # 4. Benchmark: Rule Execution
        # Set up a few standard mock compliance rules
        from framework.types import RulePriority, RuleSeverity

        rule_defs = [
            RuleDefinition(
                rule_id="COST_001",
                name="Detect OpenAI calls",
                description="Checks OpenAI SDK import usages",
                priority=RulePriority.HIGH,
                severity=RuleSeverity.HIGH,
                action="AUDIT",
                plugin_owner="CostPlugin",
                condition={"type": "imports", "contains": "openai"},
            ),
            RuleDefinition(
                rule_id="LOG_001",
                name="Check Standard Logger",
                description="Verifies file logging patterns",
                priority=RulePriority.MEDIUM,
                severity=RuleSeverity.MEDIUM,
                action="AUDIT",
                plugin_owner="LoggingPlugin",
                condition={"type": "imports", "contains": "logging"},
            ),
        ]

        from framework.learning.semantic_memory import SemanticMemory
        from framework.cache.rule_cache import RuleCache

        rule_cache = RuleCache()
        sem_memory = SemanticMemory()
        rule_ctx = RuleContext(
            repository_index=repo_index,
            execution_context=exec_ctx,
            semantic_memory=sem_memory,
            rule_cache=rule_cache,
        )

        execution_engine = RuleExecutionEngine()

        start_time = time.perf_counter()
        rule_results = execution_engine.execute_rules(rule_defs, rule_ctx)
        rule_duration = time.perf_counter() - start_time

        results["metrics"]["rule_execution"] = {
            "duration_seconds": rule_duration,
            "rules_count": len(rule_defs),
            "results_count": len(rule_results),
        }

        # Compliance & Gap detection helper
        comp_engine = ComplianceEngine()
        compliance_result = comp_engine.evaluate(
            manifest.metadata.repository_id, rule_results
        )

        gap_engine = GapDetectionEngine()
        gap_summary = gap_engine.detect_gaps(compliance_result.violations, repo_index)

        scoring = RepositoryScoring()
        score = scoring.calculate_score(repo_index, compliance_result)

        # 5. Benchmark: Patch Generation Speed
        planner = InstrumentationPlanner()
        gaps = [gap for gp in gap_summary.groups for gap in gp.gaps]

        start_time = time.perf_counter()
        changeset = planner.plan_changeset(gaps, repo_index)
        patch_duration = time.perf_counter() - start_time

        results["metrics"]["patch_planning"] = {
            "duration_seconds": patch_duration,
            "gaps_count": len(gaps),
            "planned_ops": len(changeset.operations),
        }

        # 6. Benchmark: Report Generation Speed
        report_gen = ReportGenerator()

        start_time = time.perf_counter()
        markdown_rep = report_gen.generate_markdown(
            repo_index, compliance_result, score, gap_summary, changeset, {}
        )
        json_rep = report_gen.generate_json(
            repo_index, compliance_result, score, gap_summary, changeset, {}
        )
        html_rep = report_gen.generate_html(
            repo_index, compliance_result, score, gap_summary, changeset, {}
        )
        report_duration = time.perf_counter() - start_time

        results["metrics"]["report_generation"] = {
            "duration_seconds": report_duration,
            "markdown_len_bytes": len(markdown_rep),
            "json_len_bytes": len(json_rep),
            "html_len_bytes": len(html_rep),
        }

        # 7. Benchmark: Dashboard Compilation Speed
        dashboard = CoverageDashboard()

        start_time = time.perf_counter()
        dash_html = dashboard.generate_html(
            repo_index, compliance_result, gap_summary, score
        )
        dashboard_duration = time.perf_counter() - start_time

        results["metrics"]["dashboard_compilation"] = {
            "duration_seconds": dashboard_duration,
            "dashboard_len_bytes": len(dash_html),
        }

        # Cleanup
        scanner.cleanup()

        self.memory_opt.cleanup()
        final_memory = self.memory_opt.get_memory_usage()
        results["final_memory_mb"] = final_memory
        results["memory_overhead_mb"] = final_memory - initial_memory

        # Render and save report if requested
        if output_path:
            self._save_benchmark_report(results, output_path)

        return results

    def _save_benchmark_report(self, results: Dict[str, Any], output_path: str) -> None:
        """Render results as formatted markdown tables and save to the file.

        Args:
            results: Raw metrics dictionary.
            output_path: Target report output file path.
        """
        logger.info("Saving benchmark report to: %s", output_path)
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

        lines: List[str] = [
            f"# Performance Benchmark Report — {results['repository']}",
            f"\nRun Timestamp (UTC): `{results['timestamp']}`",
            f"\nMemory Limit Configuration: `{results['system_memory_limit_mb']} MB`",
            f"\nMemory Overhead after Run: `{results['memory_overhead_mb']:.2f} MB` (Final: `{results['final_memory_mb']:.2f} MB`)",
            "\n## Pipeline Components Speed & Memory metrics",
            "\n| Component | Metric | Value | Time (sec) | Memory (Delta MB) |",
            "| --- | --- | --- | --- | --- |",
        ]

        # Scan
        sc = results["metrics"]["scan"]
        lines.append(
            f"| Repository Scanner | files scanned | {sc['total_files']} | {sc['duration_seconds']:.4f}s | {sc['memory_delta_mb']:.2f} MB |"
        )

        # AST
        ast = results["metrics"]["ast_parsing"]
        lines.append(
            f"| AST Parser (LibCST) | files parsed | {ast['indexed_python_files']} | {ast['duration_seconds']:.4f}s | {ast['memory_delta_mb']:.2f} MB |"
        )

        # Dependencies
        dep = results["metrics"]["dependencies_and_callgraph"]
        lines.append(
            f"| Dependency & Callgraph | node size | {dep['total_dependencies']} / {dep['callgraph_nodes']} | {dep['duration_seconds']:.4f}s | N/A |"
        )

        # Rules
        ru = results["metrics"]["rule_execution"]
        lines.append(
            f"| Rule Engine Execution | rules matched | {ru['rules_count']} | {ru['duration_seconds']:.4f}s | N/A |"
        )

        # Patch
        pa = results["metrics"]["patch_planning"]
        lines.append(
            f"| Patch Plan Generator | planned ops | {pa['planned_ops']} | {pa['duration_seconds']:.4f}s | N/A |"
        )

        # Reports
        re = results["metrics"]["report_generation"]
        lines.append(
            f"| Reports Formatters | formats | MD/JSON/HTML | {re['duration_seconds']:.4f}s | N/A |"
        )

        # Dashboard
        da = results["metrics"]["dashboard_compilation"]
        lines.append(
            f"| Dashboard Compilation | length | {da['dashboard_len_bytes']} B | {da['duration_seconds']:.4f}s | N/A |"
        )

        content = "\n".join(lines) + "\n"
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(content)
