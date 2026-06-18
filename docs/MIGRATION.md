# Migration Guide (v0.1.x to v1.0.0)

## High-Level Changes
Version 1.0.0 introduces parallel execution modules, incremental scanning, and centralized configuration profile overrides.

## API Compatibility Updates
- `RepositoryScanner.scan()` output is now structured inside the consolidated `RepositoryIndex` wrapper consumed by rules and checkers.
- Rule registries require schema validations. Ensure all rule objects declare `implementation_class` parameters.
- Cache directory layouts have been migrated to `.governance/cache/` to house rule indexes and AST serialization. Clear any `cache.json` created under older versions before upgrading.
