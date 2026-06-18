from typing import Any, Dict, List
from framework.interfaces.interfaces import BasePlugin

class SampleCustomPlugin(BasePlugin):
    def initialize(self, config: Any) -> None:
        self.config = config

    def register_rules(self) -> List[Dict[str, Any]]:
        return [
            {
                "rule_id": "CUSTOM_001",
                "name": "Verify custom rule",
                "description": "Custom rule demo validation",
                "priority": "LOW",
                "severity": "LOW",
                "action": "AUDIT",
                "implementation_class": self.__class__.__name__,
                "conditions": {},
            }
        ]

    def execute_rule(self, rule_id: str, context: Any) -> Any:
        # Check rule results
        from framework.models.compliance import RuleResult
        from framework.types import RuleState
        
        return RuleResult(
            rule_id=rule_id,
            state=RuleState.PASSED,
            message="Custom plugin successfully validated rule CUSTOM_001.",
            violations=[]
        )

    def shutdown(self) -> None:
        pass
