"""CLI command-line entry point for the Repository Governance Agent Framework.

Parses arguments and coordinates governance scanning, report formatting, patch planning,
dry-run preview, and developer integrations.
"""

import argparse
import sys
from typing import Any, Dict, List, Optional

# Core engines
from framework.bootstrap import bootstrap_framework

# Governance engines

# Planning and patches

# Sprint 6 reporting & dashboards
from framework.config.profiles import ProfileName

# dynamic plugins

# framework version
from framework.version import __version__
from framework.utils.helpers import FRAMEWORK_NAME, DEFAULT_CONFIG_PATH
from framework.utils.logging import setup_logger

# Performance, Observability, Benchmark and Recovery
from framework.benchmark.runner import BenchmarkRunner
from framework.orchestrator.orchestrator import FrameworkOrchestrator

logger = setup_logger(__name__)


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
        import logging

        logging.getLogger(__name__).warning(
            "Error parsing file %s: %s", file_meta.file_path, exc
        )
        return ([], [], [], [])


def run_pipeline(
    repo_path: str,
    config_path: str,
    profile_name: Optional[ProfileName] = None,
) -> Dict[str, Any]:
    """Helper to run a complete governance analysis and retrieve compiled indices, scores, and gaps.

    Args:
        repo_path: Root path of target repository to scan.
        config_path: Path to YAML configuration files.
        profile_name: Optional execution profile to apply limits.

    Returns:
        Dictionary containing index, compliance_result, gap_summary, score, and performance stats.
    """
    orchestrator = FrameworkOrchestrator()
    return orchestrator.run_scan(repo_path, config_path, profile_name)


def handle_scan(args: argparse.Namespace) -> None:
    """Scan command logic."""
    print(f"Scanning repository path: {args.repo_path}")
    orchestrator = FrameworkOrchestrator()
    res = orchestrator.run_scan(args.repo_path, args.config, args.profile)
    score = res["score"]
    comp = res["compliance_result"]

    print("\n=== Scan Completed ===")
    print(f"Compliance Rating: {score.compliance_percentage:.1f}%")
    print(f"Rule Pass Rate   : {score.rule_pass_rate:.1f}%")
    print(f"Rule Fail Rate   : {score.rule_fail_rate:.1f}%")
    print(f"Violations Count : {len(comp.violations)}")


def handle_validate(args: argparse.Namespace) -> None:
    """Validate command logic."""
    print(f"Validating rules and compile status for: {args.repo_path}")
    orchestrator = FrameworkOrchestrator()
    valid = orchestrator.run_validate(args.repo_path, args.config)

    print("\n=== Validation Completed ===")
    print(f"Validation Status  : {'PASSED' if valid else 'FAILED'}")

    if not valid:
        sys.exit(1)


def handle_plan(args: argparse.Namespace) -> None:
    """Plan command logic."""
    print(f"Planning instrumentation modifications for: {args.repo_path}")
    orchestrator = FrameworkOrchestrator()
    changeset = orchestrator.run_plan(args.repo_path, args.config)

    print("\n=== Planned Changeset ===")
    print(f"Patch ID: {changeset.patch_id}")
    print(f"Validation Status  : {changeset.validation_status}")
    print(f"Modified Files     : {changeset.modified_files}")
    print(f"Total Operations   : {len(changeset.operations)}")
    for op in changeset.operations:
        print(f"  - [{op.operation_type}] Target: {op.target_node}")


def handle_dry_run(args: argparse.Namespace) -> None:
    """Dry-run command logic."""
    print(f"Executing dry-run preview on: {args.repo_path}")
    orchestrator = FrameworkOrchestrator()
    dry_run_res = orchestrator.run_dry_run(args.repo_path, args.config)

    print("\n=== Dry-Run Output Diff ===")
    if dry_run_res.get("diff"):
        print(dry_run_res["diff"])
    else:
        print("No changes needed. Repository is fully compliant.")
    print(f"Validation Status: {dry_run_res.get('validation_status', 'FAILED')}")


def handle_report(args: argparse.Namespace) -> None:
    """Report command logic."""
    print(f"Generating scan report for: {args.repo_path}")
    orchestrator = FrameworkOrchestrator()
    out_path = orchestrator.run_report(
        args.repo_path, args.config, format=args.format, output_dir=args.output_dir
    )
    print(f"Report successfully saved to: {out_path}")


def handle_dashboard(args: argparse.Namespace) -> None:
    """Dashboard command logic."""
    print(f"Compiling coverage dashboard for: {args.repo_path}")
    orchestrator = FrameworkOrchestrator()
    out_path = orchestrator.run_dashboard(
        args.repo_path, args.config, output_dir=args.output_dir
    )
    print(f"Dashboard successfully generated at: {out_path}")


def handle_plugins(args: argparse.Namespace) -> None:
    """Plugins list command logic."""
    if args.action == "list":
        print("Scanning dynamic compliance plugins...")
        orchestrator = FrameworkOrchestrator()
        context = orchestrator.run(
            repo_path=".",
            config_path=args.config,
            target_stages={"bootstrap"},
        )
        plugins = context.runtime_configuration.get("plugins_list", [])

        print(f"\nDiscovered {len(plugins)} Plugin(s):")
        for p in plugins:
            print(f"- {p}")


def handle_rules(args: argparse.Namespace) -> None:
    """Rules list command logic."""
    if args.action == "list":
        print("Discovered rule definitions:")
        orchestrator = FrameworkOrchestrator()
        context = orchestrator.run(
            repo_path=".",
            config_path=args.config,
            target_stages={"bootstrap"},
        )
        rules = context.runtime_configuration.get("rules_list", [])
        for rule in rules:
            print(
                f"- [{rule.rule_id}] {rule.name} (Action: {rule.action}, Severity: {rule.severity})"
            )


def handle_benchmark(args: argparse.Namespace) -> None:
    """Benchmark command logic."""
    print(f"Running benchmarking suite for: {args.repo_path}")
    runner = BenchmarkRunner(config_path=args.config)
    runner.run_all_benchmarks(args.repo_path, args.output)


def run_cli(args: Optional[List[str]] = None) -> Any:
    """Parses CLI inputs and executes matching governance commands.

    Args:
        args: Command argument overrides.

    Returns:
        The execution context or parsed container.
    """
    parser = argparse.ArgumentParser(
        prog=FRAMEWORK_NAME,
        description="Repository Governance Agent Framework CLI Developer Tools",
    )
    parser.add_argument(
        "--config",
        type=str,
        default=DEFAULT_CONFIG_PATH,
        help=f"Path to framework configuration YAML (default: {DEFAULT_CONFIG_PATH})",
    )
    parser.add_argument(
        "--log-level",
        type=str,
        default=None,
        help="Override logging configuration level (DEBUG, INFO, WARNING, ERROR)",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
        help="Show version information",
    )
    parser.add_argument(
        "--profile",
        type=str,
        choices=[p.value for p in ProfileName],
        default=None,
        help="Select run preset configurations (Fast, Standard, Deep, CI, PR Review)",
    )

    subparsers = parser.add_subparsers(dest="command", required=False)

    # 1. scan
    scan_parser = subparsers.add_parser("scan", help="Run governance compliance scans")
    scan_parser.add_argument(
        "repo_path",
        type=str,
        nargs="?",
        default=".",
        help="Target repository directory path",
    )

    # 2. validate
    val_parser = subparsers.add_parser(
        "validate", help="Validate AST syntax compatibility and rule integrity"
    )
    val_parser.add_argument(
        "repo_path",
        type=str,
        nargs="?",
        default=".",
        help="Target repository directory path",
    )

    # 3. plan
    plan_parser = subparsers.add_parser(
        "plan", help="Compile gap corrections plans and patch suggestions"
    )
    plan_parser.add_argument(
        "repo_path",
        type=str,
        nargs="?",
        default=".",
        help="Target repository directory path",
    )

    # 4. dry-run
    dry_parser = subparsers.add_parser(
        "dry-run", help="Verify planned patches in-memory and display unified diffs"
    )
    dry_parser.add_argument(
        "repo_path",
        type=str,
        nargs="?",
        default=".",
        help="Target repository directory path",
    )

    # 5. report
    rep_parser = subparsers.add_parser(
        "report", help="Export scan compliance summaries to JSON, HTML, or Markdown"
    )
    rep_parser.add_argument(
        "repo_path",
        type=str,
        nargs="?",
        default=".",
        help="Target repository directory path",
    )
    rep_parser.add_argument(
        "--format",
        type=str,
        choices=["markdown", "html", "json"],
        default="markdown",
        help="Report format type",
    )
    rep_parser.add_argument(
        "--output-dir", type=str, default=".", help="Output reports target path"
    )

    # 6. dashboard
    dash_parser = subparsers.add_parser(
        "dashboard", help="Generate governance coverages visual HTML dashboards"
    )
    dash_parser.add_argument(
        "repo_path",
        type=str,
        nargs="?",
        default=".",
        help="Target repository directory path",
    )
    dash_parser.add_argument(
        "--output-dir", type=str, default=".", help="Dashboard file target destination"
    )

    # 7. plugins
    plug_parser = subparsers.add_parser("plugins", help="Dynamic plug-in operations")
    plug_parser.add_argument(
        "action", choices=["list"], default="list", help="Plug-in action commands"
    )

    # 8. rules
    rule_parser = subparsers.add_parser("rules", help="Rules query operations")
    rule_parser.add_argument(
        "action", choices=["list"], default="list", help="Rules action commands"
    )

    # 9. benchmark
    bench_parser = subparsers.add_parser(
        "benchmark", help="Run speed and memory benchmarks"
    )
    bench_parser.add_argument(
        "repo_path",
        type=str,
        nargs="?",
        default=".",
        help="Target repository directory path",
    )
    bench_parser.add_argument(
        "--output",
        type=str,
        default="benchmark_report.md",
        help="Output file path to save benchmark report",
    )

    parsed_args = parser.parse_args(args)

    if parsed_args.command is None:
        try:
            container = bootstrap_framework(
                config_path=parsed_args.config, log_level_override=parsed_args.log_level
            )
            return container
        except Exception as e:
            logger.error("CLI Bootstrap failed: %s", str(e))
            sys.exit(1)

    # Map profile to ProfileName enum if provided
    profile_enum = None
    if parsed_args.profile:
        profile_enum = ProfileName(parsed_args.profile)

    parsed_args.profile = profile_enum

    # Dispatch subcommand handler
    try:
        if parsed_args.command == "scan":
            handle_scan(parsed_args)
        elif parsed_args.command == "validate":
            handle_validate(parsed_args)
        elif parsed_args.command == "plan":
            handle_plan(parsed_args)
        elif parsed_args.command == "dry-run":
            handle_dry_run(parsed_args)
        elif parsed_args.command == "report":
            handle_report(parsed_args)
        elif parsed_args.command == "dashboard":
            handle_dashboard(parsed_args)
        elif parsed_args.command == "plugins":
            handle_plugins(parsed_args)
        elif parsed_args.command == "rules":
            handle_rules(parsed_args)
        elif parsed_args.command == "benchmark":
            handle_benchmark(parsed_args)
    except Exception as exc:
        logger.error("CLI Execution failed: %s", exc)
        sys.exit(1)


def main() -> None:
    """CLI executable main entry point."""
    run_cli()


if __name__ == "__main__":
    main()
