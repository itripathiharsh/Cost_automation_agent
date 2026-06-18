# Rule Authoring Guide

Rules represent checking assertions that verify code compliance.

## Rule Schema
Rules are defined as structured configurations containing:
- `rule_id`: Unique identifier (e.g. `COST_001`).
- `name`: Human-readable name.
- `description`: Rationale for enforcement.
- `priority`: `LOW`, `MEDIUM`, `HIGH`.
- `severity`: `LOW`, `MEDIUM`, `HIGH`.
- `action`: `AUDIT`, `WARN`, `BLOCK`, `PATCH`.
- `implementation_class`: The owner plugin class name.
- `conditions`: Custom rules configuration arguments passed to the plugin checker.

## Examples
```yaml
rule_id: "COST_001"
name: "Detect Expensive LLM call"
description: "Verify OpenAI API usage is logged"
priority: "HIGH"
severity: "HIGH"
action: "PATCH"
implementation_class: "CostPlugin"
conditions:
  type: "imports"
  contains: "openai"
```
