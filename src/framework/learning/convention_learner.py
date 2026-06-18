"""ConventionLearner — deterministic analysis of repository coding conventions.

All learning is performed without LLM calls. The learner uses frequency
analysis, regex pattern matching, and token splitting to infer naming
styles, feature names, use-cases, and helper patterns from existing code.

Part of the Learning Layer (Sprint 3).
"""

import re
from collections import Counter
from typing import Dict, List, Set
from framework.models.ast import ASTIndex, FunctionNode
from framework.models.callgraph import CallGraph
from framework.models.manifest import RepositoryManifest
from framework.utils.logging import setup_logger

logger = setup_logger(__name__)

# Common English stop-words and framework terms to exclude from feature naming
_STOP_TOKENS: Set[str] = {
    "get",
    "set",
    "is",
    "has",
    "do",
    "run",
    "make",
    "build",
    "create",
    "update",
    "delete",
    "remove",
    "add",
    "check",
    "validate",
    "init",
    "setup",
    "handle",
    "process",
    "execute",
    "call",
    "send",
    "receive",
    "fetch",
    "load",
    "save",
    "read",
    "write",
    "parse",
    "format",
    "convert",
    "test",
    "mock",
    "fixture",
    "helper",
    "util",
    "utils",
    "base",
    "main",
    "app",
    "api",
    "client",
    "server",
    "service",
    "manager",
    "handler",
    "router",
    "middleware",
    "decorator",
    "model",
    "schema",
    "config",
    "settings",
    "constant",
    "error",
    "exception",
    "logger",
    "log",
}

# Known business-domain keywords that signal a taxonomy entry
_DOMAIN_KEYWORDS: List[str] = [
    "interview",
    "assessment",
    "resume",
    "candidate",
    "question",
    "answer",
    "evaluation",
    "feedback",
    "screening",
    "coding",
    "submission",
    "score",
    "report",
    "analytics",
    "billing",
    "payment",
    "subscription",
    "user",
    "account",
    "session",
    "token",
    "auth",
    "permission",
    "notification",
    "email",
    "message",
    "chat",
    "meeting",
    "calendar",
    "schedule",
]


def _split_snake(name: str) -> List[str]:
    """Split a snake_case identifier into tokens.

    Args:
        name: A snake_case function or variable name.

    Returns:
        List of lower-case tokens.
    """
    return [t for t in name.lower().split("_") if t]


def _split_camel(name: str) -> List[str]:
    """Split a camelCase or PascalCase identifier into tokens.

    Args:
        name: A camelCase or PascalCase name.

    Returns:
        List of lower-case tokens.
    """
    tokens = re.findall(r"[A-Z]?[a-z]+|[A-Z]+(?=[A-Z]|$)", name)
    return [t.lower() for t in tokens if t]


def _tokenise(name: str) -> List[str]:
    """Tokenise any common identifier style into lower-case word tokens.

    Args:
        name: Any function or variable identifier.

    Returns:
        List of lower-case token strings.
    """
    if "_" in name:
        return _split_snake(name)
    return _split_camel(name)


class ConventionLearner:
    """Deterministic learner that infers repository-specific naming conventions.

    All methods are pure functions over their inputs — no side effects,
    no LLM calls.
    """

    def detect_naming_style(self, names: List[str]) -> str:
        """Detect the dominant naming convention among a list of identifiers.

        Args:
            names: Function or variable names to classify.

        Returns:
            One of ``"snake_case"``, ``"camelCase"``, ``"PascalCase"``,
            or ``"mixed"``.
        """
        if not names:
            return "snake_case"

        snake = sum(1 for n in names if "_" in n and n == n.lower())
        camel = sum(
            1
            for n in names
            if "_" not in n and n[:1].islower() and any(c.isupper() for c in n[1:])
        )
        pascal = sum(1 for n in names if "_" not in n and n[:1].isupper())

        counts: Dict[str, int] = {
            "snake_case": snake,
            "camelCase": camel,
            "PascalCase": pascal,
        }
        dominant = max(counts, key=lambda k: counts[k])
        total = sum(counts.values())
        if total == 0:
            return "snake_case"
        ratio = counts[dominant] / total
        if ratio < 0.6:
            return "mixed"
        logger.debug("Detected naming style: %s (ratio=%.2f)", dominant, ratio)
        return dominant

    def extract_feature_names(self, functions: List[FunctionNode]) -> List[str]:
        """Extract likely business feature names from function identifiers.

        Uses token frequency analysis to identify meaningful multi-token
        phrases that appear more than once and are not generic helpers.

        Args:
            functions: List of FunctionNode instances to analyse.

        Returns:
            Ordered list of candidate feature name strings (snake_case).
        """
        bigram_counter: Counter[str] = Counter()
        for fn in functions:
            tokens = [t for t in _tokenise(fn.name) if t not in _STOP_TOKENS]
            for i in range(len(tokens) - 1):
                bigram = f"{tokens[i]}_{tokens[i + 1]}"
                bigram_counter[bigram] += 1

        # Keep bigrams that appear in at least 2 functions
        features = [bg for bg, cnt in bigram_counter.items() if cnt >= 2]
        logger.debug("Extracted %d candidate feature names", len(features))
        return sorted(features)

    def extract_use_cases(
        self,
        functions: List[FunctionNode],
        taxonomy: List[str],
    ) -> List[str]:
        """Identify use-case labels by matching function tokens to taxonomy.

        Args:
            functions: List of FunctionNode instances.
            taxonomy: List of domain taxonomy terms learned from the repo.

        Returns:
            Deduplicated list of matched use-case strings.
        """
        use_cases: Set[str] = set()
        taxonomy_set = {t.lower() for t in taxonomy}
        for fn in functions:
            tokens = _tokenise(fn.name)
            for token in tokens:
                if token in taxonomy_set:
                    use_cases.add(token)
        result = sorted(use_cases)
        logger.debug("Extracted %d use cases", len(result))
        return result

    def extract_handler_patterns(self, functions: List[FunctionNode]) -> List[str]:
        """Identify handler function naming patterns.

        Handlers are functions whose names start with common handler prefixes
        such as ``handle_``, ``on_``, or ``process_``.

        Args:
            functions: List of FunctionNode instances to scan.

        Returns:
            List of handler function names.
        """
        handler_prefixes = ("handle_", "on_", "process_", "receive_", "dispatch_")
        handlers = [
            fn.name
            for fn in functions
            if any(fn.name.startswith(p) for p in handler_prefixes)
        ]
        logger.debug("Detected %d handler patterns", len(handlers))
        return handlers

    def extract_helper_patterns(self, functions: List[FunctionNode]) -> List[str]:
        """Identify helper function naming patterns.

        Helpers are functions that do not contain paid provider calls,
        whose names follow common helper suffix/prefix patterns.

        Args:
            functions: List of FunctionNode instances.

        Returns:
            List of helper function name patterns.
        """
        helper_signals = ("_helper", "_util", "_client", "_service", "_manager")
        helpers: List[str] = []
        for fn in functions:
            if not fn.contains_paid_call:
                if any(sig in fn.name for sig in helper_signals):
                    helpers.append(fn.name)
        logger.debug("Detected %d helper patterns", len(helpers))
        return helpers

    def infer_taxonomy(
        self,
        ast_index: ASTIndex,
        manifest: RepositoryManifest,
    ) -> List[str]:
        """Infer the business domain taxonomy from function names and file paths.

        Matches tokens from function names and file paths against the global
        domain keyword list. Returns a deduplicated, sorted list of matches.

        Args:
            ast_index: Parsed AST index for the repository.
            manifest: Repository manifest (provides file paths).

        Returns:
            Sorted list of inferred taxonomy terms.
        """
        found: Set[str] = set()
        # Check function names
        for fn in ast_index.functions:
            for token in _tokenise(fn.name):
                if token in _DOMAIN_KEYWORDS:
                    found.add(token)
        # Check file paths
        for f in manifest.files:
            path_tokens = re.split(r"[/\\._\-]", f.file_path.lower())
            for token in path_tokens:
                if token in _DOMAIN_KEYWORDS:
                    found.add(token)
        result = sorted(found)
        logger.info("Inferred taxonomy: %s", result)
        return result

    def learn_logging_convention(self, ast_index: ASTIndex) -> str:
        """Detect the logging style used across the repository.

        Args:
            ast_index: Parsed AST index.

        Returns:
            One of ``"logging"`` (standard library), ``"structlog"``,
            ``"loguru"``, or ``"unknown"``.
        """
        import_modules = {imp.module for imp in ast_index.imports}
        if "structlog" in import_modules:
            return "structlog"
        if "loguru" in import_modules:
            return "loguru"
        if "logging" in import_modules:
            return "logging"
        # Check for logger usage in function names / decorators
        for fn in ast_index.functions:
            if fn.contains_logger:
                return "logging"
        return "unknown"

    def learn_context_variables(self, call_graph: CallGraph) -> Dict[str, str]:
        """Extract commonly propagated context variable names from the call graph.

        Args:
            call_graph: The repository call graph.

        Returns:
            Dictionary mapping context variable aliases to standard keys.
            e.g. ``{"func_name": "function_name", "token": "user_token"}``
        """
        # Gather all context variable names from context flows
        variable_counter: Counter[str] = Counter()
        for flow in call_graph.context_flow:
            variable_counter[flow.context_variable] += 1

        # Map high-frequency context variables to standard keys
        context_map: Dict[str, str] = {}
        standard_keys = {
            "func_name": "function_name",
            "function_name": "function_name",
            "token": "user_token",
            "user_token": "user_token",
            "user_id": "user_id",
            "request_id": "request_id",
            "req_id": "request_id",
            "session_id": "session_id",
            "correlation_id": "correlation_id",
        }
        for var, count in variable_counter.items():
            if count >= 1:
                canonical = standard_keys.get(var, var)
                context_map[var] = canonical
        logger.debug("Learned %d context variable mappings", len(context_map))
        return context_map
