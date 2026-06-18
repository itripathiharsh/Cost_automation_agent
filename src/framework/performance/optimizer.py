"""Performance Optimizer component to enable parallel scanning, parsing, rules execution and reporting.

Part of Sprint 7 - Performance and Scalability.
"""

import os
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
from typing import Any, Callable, Dict, List, Optional, TypeVar

from framework.utils.logging import setup_logger

logger = setup_logger(__name__)

T = TypeVar("T")
R = TypeVar("R")


class PerformanceOptimizer:
    """Manages parallel worker pools for high-throughput repository scanning, parsing, and analysis."""

    def __init__(
        self,
        worker_count: Optional[int] = None,
        use_processes: bool = False,
        batch_size: int = 100,
    ) -> None:
        """Initialize PerformanceOptimizer.

        Args:
            worker_count: Number of worker threads/processes. Defaults to cpu_count.
            use_processes: Use multiprocessing (True) or multithreading (False).
            batch_size: Chunk size for processing collections.
        """
        self.worker_count = worker_count or os.cpu_count() or 4
        self.use_processes = use_processes
        self.batch_size = batch_size
        logger.info(
            "PerformanceOptimizer initialized with %d workers (mode: %s, batch_size: %d)",
            self.worker_count,
            "processes" if use_processes else "threads",
            batch_size,
        )

    def parallel_map(
        self,
        func: Callable[[T], R],
        items: List[T],
        custom_worker_count: Optional[int] = None,
        custom_use_processes: Optional[bool] = None,
    ) -> List[R]:
        """Apply a function to items in parallel using process or thread pool.

        Args:
            func: The function to apply to each item.
            items: List of items to process.
            custom_worker_count: Override worker count.
            custom_use_processes: Override process/thread choice.

        Returns:
            List of results in the same order as input items.
        """
        workers = custom_worker_count or self.worker_count
        proc = (
            custom_use_processes
            if custom_use_processes is not None
            else self.use_processes
        )

        if not items:
            return []

        # Fallback to synchronous if workers <= 1 or only 1 item
        if workers <= 1 or len(items) == 1:
            return [func(item) for item in items]

        results: List[R] = []
        executor_cls = ProcessPoolExecutor if proc else ThreadPoolExecutor

        logger.debug(
            "Executing parallel map on %d items using %s with %d workers",
            len(items),
            executor_cls.__name__,
            workers,
        )

        with executor_cls(max_workers=workers) as executor:
            # We map batch items or individuals
            # Mapping individual items with futures
            futures_map = {
                executor.submit(func, item): i for i, item in enumerate(items)
            }

            # Reconstruct in order
            ordered_results: Dict[int, R] = {}
            for future in as_completed(futures_map):
                idx = futures_map[future]
                try:
                    ordered_results[idx] = future.result()
                except Exception as exc:
                    logger.error("Error processing item at index %d: %s", idx, str(exc))
                    # Propagate or insert None/exception? Let's propagate or raise
                    raise exc

            results = [ordered_results[i] for i in range(len(items))]

        return results

    def parallel_scan(
        self, files: List[str], scan_fn: Callable[[str], Any]
    ) -> List[Any]:
        """Parallel repository file scanning. Highly IO-bound, defaults to threads.

        Args:
            files: List of file paths.
            scan_fn: Scanning callable.

        Returns:
            List of scan result metadata.
        """
        # IO bound, threads are typically faster & lower overhead
        return self.parallel_map(scan_fn, files, custom_use_processes=False)

    def parallel_ast_parse(
        self, files: List[Any], parse_fn: Callable[[Any], Any]
    ) -> List[Any]:
        """Parallel AST parsing. Highly CPU-bound, benefits from process pool.

        Args:
            files: List of file objects.
            parse_fn: Parsing function.

        Returns:
            List of parsed visitors/nodes.
        """
        # CPU bound, use process pool unless disabled
        return self.parallel_map(
            parse_fn, files, custom_use_processes=self.use_processes
        )

    def parallel_rule_execution(
        self, rules: List[Any], exec_fn: Callable[[Any], Any]
    ) -> List[Any]:
        """Parallel rule evaluation across available worker pool.

        Args:
            rules: List of rules.
            exec_fn: Rule execution function.

        Returns:
            List of rule evaluation results.
        """
        # CPU bound or IO (if calling LLMs), use threads or processes
        return self.parallel_map(exec_fn, rules, custom_use_processes=False)

    def parallel_report_generation(self, tasks: List[Callable[[], str]]) -> List[str]:
        """Parallel generation of reports (markdown, json, html, charts).

        Args:
            tasks: List of report generator tasks.

        Returns:
            List of generated string outputs.
        """

        def invoke_task(t: Callable[[], str]) -> str:
            return t()

        return self.parallel_map(invoke_task, tasks, custom_use_processes=False)
