"""Memory Optimizer component to manage lazy loading, streaming, cache eviction, and memory profiling.

Part of Sprint 7 - Performance and Scalability.
"""

import gc
import os
import sys
from typing import Any, Callable, Generator, List, Optional, TypeVar

from framework.utils.logging import setup_logger

logger = setup_logger(__name__)

T = TypeVar("T")


class MemoryOptimizer:
    """Provides memory management utilities including streaming file iteration, chunking, and memory profiling."""

    def __init__(self, memory_limit_mb: float = 1024.0) -> None:
        """Initialize MemoryOptimizer.

        Args:
            memory_limit_mb: Memory ceiling in Megabytes. Cache eviction will trigger when exceeded.
        """
        self.memory_limit_mb = memory_limit_mb
        logger.info("MemoryOptimizer initialized with limit %d MB", memory_limit_mb)

    @staticmethod
    def get_memory_usage() -> float:
        """Returns the current resident set size (RSS) memory usage of the process in MB.

        Returns:
            Current memory usage in MB.
        """
        try:
            import psutil

            process = psutil.Process(os.getpid())
            return float(process.memory_info().rss / (1024 * 1024))
        except ImportError:
            # Fallback for systems without psutil
            if sys.platform != "win32":
                try:
                    import resource

                    return float(
                        resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
                    )
                except ImportError:
                    pass
            return 0.0

    def check_and_evict(
        self, cache: dict[str, Any], eviction_fn: Optional[Callable[[Any], None]] = None
    ) -> bool:
        """Inspect memory usage and evict items from cache if memory exceeds the limit.

        Args:
            cache: Cache dictionary to evict from.
            eviction_fn: Optional callback when an item is evicted.

        Returns:
            True if eviction occurred, False otherwise.
        """
        current_mem = self.get_memory_usage()
        if current_mem > self.memory_limit_mb:
            logger.warning(
                "Memory usage (%.2f MB) exceeds limit (%.2f MB). Evicting cache...",
                current_mem,
                self.memory_limit_mb,
            )

            # Simple eviction: clear half the cache (oldest or arbitrary since dict is ordered in 3.7+)
            num_to_evict = len(cache) // 2
            if num_to_evict > 0:
                keys_to_evict = list(cache.keys())[:num_to_evict]
                for k in keys_to_evict:
                    item = cache.pop(k)
                    if eviction_fn:
                        eviction_fn(item)

                # Force garbage collection
                self.cleanup()
                logger.info(
                    "Evicted %d items from cache. Current memory: %.2f MB",
                    num_to_evict,
                    self.get_memory_usage(),
                )
                return True
        return False

    def cleanup(self) -> None:
        """Force Python garbage collection and release unused memory blocks."""
        logger.debug("Running MemoryOptimizer cleanup / gc.collect()...")
        gc.collect()

    def stream_scan(
        self,
        repo_path: str,
        ignored_patterns: List[str],
    ) -> Generator[str, None, None]:
        """Streams absolute file paths from repository recursively, avoiding loading full lists in memory.

        Args:
            repo_path: Path to target repository directory.
            ignored_patterns: List of glob/folder patterns to skip.

        Yields:
            String path of matching files.
        """
        import fnmatch

        logger.info("Streaming files from: %s", repo_path)
        for root, dirs, files in os.walk(repo_path):
            # Prune directory search if matching ignored patterns
            rel_dir_path = os.path.relpath(root, repo_path)
            if rel_dir_path == ".":
                rel_dir_path = ""

            skip_dir = False
            for pattern in ignored_patterns:
                if pattern in rel_dir_path.split(os.sep) or rel_dir_path == pattern:
                    skip_dir = True
                    break

            if skip_dir:
                dirs[:] = []  # Don't walk directories inside this ignored dir
                continue

            for file in files:
                rel_file_path = os.path.join(rel_dir_path, file).replace(os.sep, "/")

                # Check ignore rules
                is_ignored = False
                for pattern in ignored_patterns:
                    if pattern in rel_file_path.split("/") or fnmatch.fnmatch(
                        file, pattern
                    ):
                        is_ignored = True
                        break

                if not is_ignored:
                    yield os.path.join(root, file).replace(os.sep, "/")

    def chunk_items(
        self, items: List[T], chunk_size: int = 500
    ) -> Generator[List[T], None, None]:
        """Splits an input collection into smaller chunks for sequential streaming or evaluation.

        Args:
            items: Master list of items.
            chunk_size: Size of each yield.

        Yields:
            Subset list of items.
        """
        for i in range(0, len(items), chunk_size):
            yield items[i : i + chunk_size]
