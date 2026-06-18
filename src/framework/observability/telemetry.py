"""Telemetry Manager to collect framework metrics (CPU, Memory, LLM Cost, Rules execution) and export in JSON / Prometheus format.

Part of Sprint 7 - Observability.
"""

import json
from typing import Any, Dict, List

from framework.utils.logging import setup_logger

logger = setup_logger(__name__)


class TelemetryManager:
    """Collects runtime execution and performance metrics, generating JSON/Prometheus exports."""

    def __init__(self) -> None:
        """Initialize TelemetryManager."""
        self.metrics: Dict[str, Any] = {
            "execution_times": {},
            "cpu_usages": [],
            "memory_usages": [],
            "cache_hits": {"hits": 0, "misses": 0},
            "llm_costs": {"tokens": 0, "cost_usd": 0.0},
            "rule_metrics": {},
            "plugin_metrics": {},
        }
        logger.info("TelemetryManager initialized")

    def record_execution_time(self, name: str, duration_sec: float) -> None:
        """Record execution duration of a named operation."""
        self.metrics["execution_times"][name] = duration_sec
        logger.debug("Telemetry: %s took %.4fs", name, duration_sec)

    def record_cpu_usage(self, cpu_percent: float) -> None:
        """Record a CPU usage percentage sample."""
        self.metrics["cpu_usages"].append(cpu_percent)

    def record_memory_usage(self, mem_mb: float) -> None:
        """Record process memory utilization in Megabytes."""
        self.metrics["memory_usages"].append(mem_mb)

    def record_cache_hit(self, cache_type: str, hit: bool) -> None:
        """Record cache query hit or miss count."""
        if hit:
            self.metrics["cache_hits"]["hits"] += 1
        else:
            self.metrics["cache_hits"]["misses"] += 1

    def record_llm_cost(self, tokens: int, cost_usd: float) -> None:
        """Accumulate token counts and USD costs."""
        self.metrics["llm_costs"]["tokens"] += tokens
        self.metrics["llm_costs"]["cost_usd"] += cost_usd

    def record_rule_execution(
        self, rule_id: str, duration_sec: float, success: bool
    ) -> None:
        """Record rules duration and evaluation results."""
        if rule_id not in self.metrics["rule_metrics"]:
            self.metrics["rule_metrics"][rule_id] = {
                "executions": 0,
                "total_duration": 0.0,
                "successes": 0,
                "failures": 0,
            }

        m = self.metrics["rule_metrics"][rule_id]
        m["executions"] += 1
        m["total_duration"] += duration_sec
        if success:
            m["successes"] += 1
        else:
            m["failures"] += 1

    def record_plugin_execution(self, plugin_name: str, duration_sec: float) -> None:
        """Record plugin initialization or execution duration."""
        if plugin_name not in self.metrics["plugin_metrics"]:
            self.metrics["plugin_metrics"][plugin_name] = {
                "executions": 0,
                "total_duration": 0.0,
            }
        m = self.metrics["plugin_metrics"][plugin_name]
        m["executions"] += 1
        m["total_duration"] += duration_sec

    def record_error(self, name: str, err_msg: str) -> None:
        """Record a pipeline stage or orchestrator execution error.

        Args:
            name: Name or stage identifier where error occurred.
            err_msg: Detailed error description.
        """
        if "errors" not in self.metrics:
            self.metrics["errors"] = {}
        self.metrics["errors"][name] = err_msg
        logger.error("Telemetry error recorded for %s: %s", name, err_msg)

    def get_cache_hit_rate(self) -> float:
        """Calculate the cache hit percentage.

        Returns:
            Ratio of hits / total queries.
        """
        hits = self.metrics["cache_hits"]["hits"]
        total = hits + self.metrics["cache_hits"]["misses"]
        return hits / total if total > 0 else 0.0

    def export_json(self, filepath: str) -> None:
        """Export raw metrics to a local JSON file path.

        Args:
            filepath: Target destination file path.
        """
        try:
            # Add final summaries
            summary = self.get_summary()
            data_to_save = {
                **self.metrics,
                "summary": summary,
            }
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(data_to_save, f, indent=2)
            logger.info("Telemetry: exported metrics to %s", filepath)
        except Exception as e:
            logger.error("Failed to export telemetry JSON: %s", str(e))

    def get_summary(self) -> Dict[str, Any]:
        """Compile a simple summary dictionary of all telemetry values."""
        avg_cpu = (
            sum(self.metrics["cpu_usages"]) / len(self.metrics["cpu_usages"])
            if self.metrics["cpu_usages"]
            else 0.0
        )
        avg_mem = (
            sum(self.metrics["memory_usages"]) / len(self.metrics["memory_usages"])
            if self.metrics["memory_usages"]
            else 0.0
        )
        return {
            "avg_cpu_percent": avg_cpu,
            "avg_memory_mb": avg_mem,
            "cache_hit_rate": self.get_cache_hit_rate(),
            "total_llm_cost_usd": self.metrics["llm_costs"]["cost_usd"],
            "total_llm_tokens": self.metrics["llm_costs"]["tokens"],
        }

    def export_prometheus(self) -> str:
        """Convert metrics to Prometheus text exposition format (version 0.0.4).

        Returns:
            String payload containing prometheus metrics list.
        """
        lines: List[str] = []

        # Helper to format a prometheus metric line
        def write_metric(
            name: str, value: Any, mtype: str = "gauge", help_str: str = ""
        ) -> None:
            if help_str:
                lines.append(f"# HELP {name} {help_str}")
            lines.append(f"# TYPE {name} {mtype}")
            lines.append(f"{name} {value}")

        # 1. Execution times
        for name, duration in self.metrics["execution_times"].items():
            clean_name = name.lower().replace(" ", "_").replace("-", "_")
            write_metric(
                f'governance_execution_duration_seconds{{operation="{clean_name}"}}',
                duration,
                "gauge",
                "Execution duration of operations in seconds",
            )

        # 2. CPU and Memory
        avg_cpu = (
            sum(self.metrics["cpu_usages"]) / len(self.metrics["cpu_usages"])
            if self.metrics["cpu_usages"]
            else 0.0
        )
        write_metric(
            "governance_cpu_usage_percent",
            avg_cpu,
            "gauge",
            "Average CPU utilization percent",
        )

        avg_mem = (
            sum(self.metrics["memory_usages"]) / len(self.metrics["memory_usages"])
            if self.metrics["memory_usages"]
            else 0.0
        )
        write_metric(
            "governance_memory_usage_bytes",
            avg_mem * 1024 * 1024,
            "gauge",
            "Average memory usage in bytes",
        )

        # 3. Cache hits
        write_metric(
            "governance_cache_hits_total",
            self.metrics["cache_hits"]["hits"],
            "counter",
            "Total cache query hits",
        )
        write_metric(
            "governance_cache_misses_total",
            self.metrics["cache_hits"]["misses"],
            "counter",
            "Total cache query misses",
        )
        write_metric(
            "governance_cache_hit_rate",
            self.get_cache_hit_rate(),
            "gauge",
            "Cache hit rate percentage",
        )

        # 4. LLM
        write_metric(
            "governance_llm_tokens_total",
            self.metrics["llm_costs"]["tokens"],
            "counter",
            "Total LLM tokens consumed",
        )
        write_metric(
            "governance_llm_cost_usd",
            self.metrics["llm_costs"]["cost_usd"],
            "counter",
            "Total LLM cost in USD",
        )

        # 5. Rule execution metrics
        for rule_id, rule_m in self.metrics["rule_metrics"].items():
            write_metric(
                f'governance_rule_execution_count{{rule_id="{rule_id}"}}',
                rule_m["executions"],
                "counter",
                "Total executions of a rule",
            )
            write_metric(
                f'governance_rule_duration_seconds{{rule_id="{rule_id}"}}',
                rule_m["total_duration"],
                "counter",
                "Total execution duration of a rule in seconds",
            )
            write_metric(
                f'governance_rule_success_count{{rule_id="{rule_id}"}}',
                rule_m["successes"],
                "counter",
                "Total successful completions of a rule",
            )
            write_metric(
                f'governance_rule_failure_count{{rule_id="{rule_id}"}}',
                rule_m["failures"],
                "counter",
                "Total violations or failures of a rule",
            )

        # 6. Plugin metrics
        for plugin, plugin_m in self.metrics["plugin_metrics"].items():
            write_metric(
                f'governance_plugin_execution_count{{plugin="{plugin}"}}',
                plugin_m["executions"],
                "counter",
                "Total plugin activations",
            )
            write_metric(
                f'governance_plugin_duration_seconds{{plugin="{plugin}"}}',
                plugin_m["total_duration"],
                "counter",
                "Total plugin execution duration in seconds",
            )

        # Expose final newline
        return "\n".join(lines) + "\n"
