"""Patching and planning services package."""

from framework.patch.planner import InstrumentationPlanner
from framework.patch.propagation import ContextPropagationEngine
from framework.patch.change_planner import ChangePlanner
from framework.patch.generator import PatchGenerator
from framework.patch.resolver import ConflictResolver
from framework.patch.rollback import RollbackEngine
from framework.patch.validation import ValidationEngine
from framework.patch.diff import DiffGenerator
from framework.patch.dry_run import DryRunEngine

__all__ = [
    "InstrumentationPlanner",
    "ContextPropagationEngine",
    "ChangePlanner",
    "PatchGenerator",
    "ConflictResolver",
    "RollbackEngine",
    "ValidationEngine",
    "DiffGenerator",
    "DryRunEngine",
]
