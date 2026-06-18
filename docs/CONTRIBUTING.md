# Contribution Guide

## Workflows
1. Fork repository and create a new branch: `feature/my-enhancement`.
2. Ensure you add type hints and docstrings.
3. Write matching unit and integration test modules.
4. Run all linters and code checks before raising PR:
   ```bash
   black src/ tests/
   ruff check src/ tests/
   mypy src/
   pytest
   ```
5. Ensure zero warnings and 100% test pass rates.
