# Developer Guide

## Repository Layout
- `src/framework/config/`: Configuration parser and profiles.
- `src/framework/scanner/`: Folder and ZIP scanning logic.
- `src/framework/ast/`: LibCST Python AST analysis.
- `src/framework/dependency/`: Dependency resolution.
- `src/framework/rules/`: Compliance registry, validation, and engine.
- `src/framework/patch/`: Planner, generator, and conflicts resolver.
- `src/framework/reporting/`: JSON, MD, and HTML generation.
- `src/framework/performance/`: Worker pools, caching, and streaming scan optimizations.
- `src/framework/observability/`: Telemetry collecting and Prometheus exports.
- `src/framework/security/`: Path traversals blocking and secret masking.
- `src/framework/release/`: Tagging and building manager.

## Local Setup
1. Clone repo.
2. Initialize environment:
   ```bash
   pip install -e .
   ```
3. Run tests:
   ```bash
   pytest
   ```
