# Plugin Development Guide

Compliance checkers are written as classes inheriting from `BasePlugin` (or conforming to plugin interface).

## Plugin Template
```python
from typing import Any, Dict, List
from framework.interfaces.interfaces import BasePlugin

class CustomPlugin(BasePlugin):
    def initialize(self, config: Any) -> None:
        self.config = config

    def register_rules(self) -> List[Dict[str, Any]]:
        return [
            {
                "rule_id": "CUSTOM_001",
                "name": "Verify custom header",
                "description": "Ensure files start with standard comments",
                "priority": "LOW",
                "severity": "LOW",
                "action": "AUDIT",
                "implementation_class": self.__class__.__name__,
                "conditions": {},
            }
        ]

    def execute_rule(self, rule_id: str, context: Any) -> Any:
        # Compliance logic
        pass

    def shutdown(self) -> None:
        pass
```
Plugins are placed in the configured plugin directory (`src/framework/plugins` by default) and auto-discovered.
