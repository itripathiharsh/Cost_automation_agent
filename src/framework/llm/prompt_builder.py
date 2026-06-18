"""PromptBuilder — constructs modular, repository-aware LLM prompts.

All prompts are built from PromptTemplate dataclasses — no raw f-strings
scattered through business logic. Templates are versioned and can be
swapped independently of the components that use them.

Part of the LLM Abstraction Layer (Sprint 3).
"""

from dataclasses import dataclass
from typing import List
from framework.models.semantic import CodeChunk, SemanticContext
from framework.models.repository_index import RepositoryIndex
from framework.utils.logging import setup_logger
from framework.version import __version__

logger = setup_logger(__name__)


@dataclass(frozen=True)
class PromptTemplate:
    """Immutable prompt template with named slots.

    Attributes:
        name: Unique template identifier.
        version: Semantic version string.
        system_prefix: Instruction preamble placed before the context block.
        context_block_label: Label for the context section.
        task_suffix: Task instruction placed after the context block.
    """

    name: str
    version: str
    system_prefix: str
    context_block_label: str
    task_suffix: str


# ------------------------------------------------------------------
# Built-in templates
# ------------------------------------------------------------------

CLASSIFICATION_TEMPLATE = PromptTemplate(
    name="function_classification",
    version="1.0.0",
    system_prefix=(
        "You are a senior software architect analysing a repository codebase.\n"
        "Your task is to classify a function's business role based on its code "
        "and the repository conventions provided.\n"
        "Respond ONLY with a valid JSON object — no markdown, no explanation."
    ),
    context_block_label="## Repository Context",
    task_suffix=(
        "Based on the context above, classify the function and respond with:\n"
        "{\n"
        '  "feature_name": "<snake_case feature name matching repository conventions>",\n'
        '  "use_case": "<domain use case>",\n'
        '  "confidence": <float between 0.0 and 1.0>\n'
        "}"
    ),
)

CONVENTION_SUMMARY_TEMPLATE = PromptTemplate(
    name="convention_summary",
    version="1.0.0",
    system_prefix=(
        "You are a code analysis expert.\n"
        "Review the repository summary provided and identify naming conventions, "
        "business domain terms, and helper patterns.\n"
        "Respond ONLY with a valid JSON object."
    ),
    context_block_label="## Repository Summary",
    task_suffix=(
        "Summarise the conventions with:\n"
        "{\n"
        '  "naming_style": "<snake_case|camelCase|PascalCase|mixed>",\n'
        '  "business_terms": ["<term1>", "<term2>"],\n'
        '  "helper_patterns": ["<pattern1>"],\n'
        '  "confidence": <float>\n'
        "}"
    ),
)


class PromptBuilder:
    """Assembles fully-formed LLM prompts from templates and repository context.

    All construction methods are pure functions over their inputs and
    return a complete prompt string ready for ``LLMProvider.complete()``.
    """

    def build_classification_prompt(
        self,
        context: SemanticContext,
        chunk: CodeChunk,
        provider: str = "Claude",
    ) -> str:
        """Construct a function classification prompt.

        Args:
            context: SemanticContext with imports, call chain, and convention hints.
            chunk: CodeChunk containing the function source lines.
            provider: Target LLM provider name.

        Returns:
            Complete prompt string for function classification.
        """
        template = CLASSIFICATION_TEMPLATE
        metadata_header = (
            f"# prompt_version: {template.version}\n"
            f"# provider: {provider}\n"
            f"# framework_version: {__version__}\n\n"
        )
        parts: List[str] = [template.system_prefix, ""]
        parts.append(template.context_block_label)
        parts.append("")

        # Convention hints
        if context.convention_hints:
            parts.append("### Known Repository Conventions")
            for key, val in context.convention_hints.items():
                parts.append(f"- {key}: {val}")
            parts.append("")

        # Call chain
        if context.call_chain:
            parts.append("### Call Chain")
            parts.append(" → ".join(context.call_chain))
            parts.append("")

        # Imports
        if context.imports:
            parts.append("### Relevant Imports")
            parts.extend(f"  import {imp}" for imp in context.imports[:10])
            parts.append("")

        # Helper signatures
        if context.helper_signatures:
            parts.append("### Helper Signatures")
            parts.extend(f"  {sig}" for sig in context.helper_signatures[:5])
            parts.append("")

        # Function source
        parts.append(f"### Function: {context.function_name}")
        parts.append(f"# File: {context.file_path}")
        if chunk.code_lines:
            parts.extend(chunk.code_lines)
        parts.append("")
        parts.append(template.task_suffix)
        prompt = "\n".join(parts)
        logger.debug(
            "PromptBuilder: built classification prompt for %s (~%d chars)",
            context.function_name,
            len(prompt),
        )
        return metadata_header + prompt

    def build_convention_prompt(
        self, index: RepositoryIndex, provider: str = "Claude"
    ) -> str:
        """Construct a repository convention summary prompt.

        Args:
            index: The full RepositoryIndex.
            provider: Target LLM provider name.

        Returns:
            Complete prompt string for convention summarisation.
        """
        template = CONVENTION_SUMMARY_TEMPLATE
        metadata_header = (
            f"# prompt_version: {template.version}\n"
            f"# provider: {provider}\n"
            f"# framework_version: {__version__}\n\n"
        )
        parts: List[str] = [template.system_prefix, ""]
        parts.append(template.context_block_label)
        parts.append("")

        # Repository overview
        manifest = index.repository_manifest
        parts.append(f"Repository: {manifest.repository_name}")
        parts.append(f"Languages: {', '.join(manifest.languages)}")
        parts.append(f"Frameworks: {', '.join(manifest.frameworks)}")
        parts.append(f"Total files: {manifest.metadata.total_files}")
        parts.append("")

        # Sample function names
        sample_fns = index.ast_index.functions[:20]
        if sample_fns:
            parts.append("### Sample Function Names")
            parts.extend(f"  {fn.name}" for fn in sample_fns)
            parts.append("")

        # Existing convention if partial
        if index.repository_convention:
            conv = index.repository_convention
            parts.append("### Partially-Learned Conventions")
            parts.append(f"  logging_style: {conv.logging_style}")
            parts.append(f"  taxonomy: {conv.business_taxonomy[:5]}")
            parts.append("")

        parts.append(template.task_suffix)
        prompt = "\n".join(parts)
        logger.debug("PromptBuilder: built convention prompt (~%d chars)", len(prompt))
        return metadata_header + prompt
