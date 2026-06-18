"""Execution Profiles configuration helper for the Repository Governance Framework.

Defines profiles such as Fast, Standard, Deep, CI, and PR Review to adjust rule matching,
LLM enablement, caching parameters, and strict validation checks.
"""

import logging
from enum import Enum
from typing import Any, Dict

logger = logging.getLogger(__name__)


class ProfileName(str, Enum):
    """Presets mapping of governance run configurations."""

    FAST = "Fast"
    STANDARD = "Standard"
    DEEP = "Deep"
    CI = "CI"
    PR_REVIEW = "PR Review"


class ExecutionProfile:
    """Configures system parameter configurations tailored for running targets."""

    @staticmethod
    def get_profile_settings(profile: ProfileName) -> Dict[str, Any]:
        """Returns the configuration parameter overrides associated with a profile name.

        Args:
            profile: ProfileName enum selection.

        Returns:
            Dictionary containing parameter overrides.
        """
        logger.debug("Loading settings for execution profile: %s", profile.value)

        if profile == ProfileName.FAST:
            return {
                "use_llm": False,
                "enable_cache": True,
                "validation_level": "BASIC",
                "rules_filter": ["COST_001"],  # Subset of rules
                "fail_threshold": "CRITICAL",
            }
        elif profile == ProfileName.DEEP:
            return {
                "use_llm": True,
                "enable_cache": False,
                "validation_level": "STRICT",
                "rules_filter": [],  # Run all
                "fail_threshold": "LOW",
            }
        elif profile == ProfileName.CI:
            return {
                "use_llm": False,
                "enable_cache": True,
                "validation_level": "STRICT",
                "rules_filter": [],
                "fail_threshold": "HIGH",
            }
        elif profile == ProfileName.PR_REVIEW:
            return {
                "use_llm": True,
                "enable_cache": True,
                "validation_level": "BASIC",
                "rules_filter": [],
                "fail_threshold": "MEDIUM",
            }
        else:  # Standard
            return {
                "use_llm": True,
                "enable_cache": True,
                "validation_level": "STANDARD",
                "rules_filter": [],
                "fail_threshold": "HIGH",
            }
