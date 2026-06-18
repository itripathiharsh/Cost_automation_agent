# API Reference

## Central Core Modules

### `PerformanceOptimizer`
Coordinates parallel operations using Thread/Process executors.
- `parallel_scan(files, scan_fn)`: parallel scanner.
- `parallel_ast_parse(files, parse_fn)`: parallel AST compiler.
- `parallel_rule_execution(rules, exec_fn)`: parallel evaluation.

### `IncrementalExecutionEngine`
Minimizes scope of scanning based on cache files.
- `execute_incremental(repo_path, rules, plugins, ctx, engine)`: incremental compliance run.

### `MemoryOptimizer`
Keeps footprint memory minimal.
- `get_memory_usage()`: returns current process usage in MB.
- `check_and_evict(cache, eviction_fn)`: evicts items to stay below threshold.
- `stream_scan(repo_path, ignores)`: streams paths via directory walks.

### `TelemetryManager`
Accumulates execution metrics.
- `export_json(filepath)`: exports raw values.
- `export_prometheus()`: returns Prometheus metric exposition format.

### `SecurityHardener`
Handles safe boundaries validation.
- `validate_safe_path(target)`: detects path traversals.
- `mask_secrets(text)`: redacts credentials.
