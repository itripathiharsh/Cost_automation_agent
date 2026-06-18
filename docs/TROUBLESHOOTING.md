# Troubleshooting Guide

## Common Issues & Solutions

### LibCST AST Parsing fails on syntax errors
- **Symptom**: `ASTParsingError` raised on scan.
- **Solution**: The framework targets Python 3.11+. Files using newer Python syntax or containing invalid syntax may trigger exceptions. Use `framework validate` to verify source file compatibility.

### Memory Overhead is High
- **Symptom**: Scan aborts or process killed due to memory exhaustion.
- **Solution**: Switch to `MemoryOptimizer` chunked scanning. Adjust memory ceiling configuration in YAML or decrease workers batch size to release cached AST blocks.

### Rule Invalidation is bypassed
- **Symptom**: Rule modifications are not showing up in fresh scans.
- **Solution**: The cached results might be loaded. Run scan with a deep profile or manually clear cache files:
  ```bash
  rm -rf .governance/cache/*
  ```
