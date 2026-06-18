"""Provider Detector component mapping imports and syntax calls to paid service usage.

Part of the Repository Intelligence Layer (Sprint 2).
"""

import re
from typing import Any, Dict, List, Optional, Tuple

from framework.models.dependency import Provider, ProviderUsage
from framework.types import ProviderCategory
from framework.utils.logging import setup_logger

logger = setup_logger(__name__)

# Map SDK name to provider attributes
PROVIDER_DEFS: dict[str, dict[str, Any]] = {
    "openai": {
        "name": "OpenAI",
        "category": ProviderCategory.LLM,
        "supported_models": [
            "gpt-4o",
            "gpt-4-turbo",
            "gpt-3.5-turbo",
            "dall-e-3",
            "text-embedding-3-small",
        ],
        "patterns": [
            r"OpenAI\(",
            r"AsyncOpenAI\(",
            r"\.chat\.completions\.create",
            r"\.embeddings\.create",
            r"\.images\.generate",
            r"openai\.ChatCompletion",
            r"api\.openai\.com",
        ],
    },
    "anthropic": {
        "name": "Anthropic",
        "category": ProviderCategory.LLM,
        "supported_models": ["claude-3-5-sonnet", "claude-3-opus", "claude-3-haiku"],
        "patterns": [
            r"Anthropic\(",
            r"AsyncAnthropic\(",
            r"\.messages\.create",
            r"api\.anthropic\.com",
        ],
    },
    "google-generativeai": {
        "name": "Google",
        "category": ProviderCategory.LLM,
        "supported_models": [
            "gemini-1.5-pro",
            "gemini-1.5-flash",
            "text-embedding-004",
        ],
        "patterns": [
            r"genai\.GenerativeModel",
            r"GenerativeModel\(",
            r"\.generate_content",
            r"generativelanguage\.googleapis\.com",
        ],
    },
    "groq": {
        "name": "Groq",
        "category": ProviderCategory.LLM,
        "supported_models": ["llama3-70b-8192", "mixtral-8x7b-32768"],
        "patterns": [
            r"Groq\(",
            r"\.chat\.completions\.create",
        ],
    },
    "playht": {
        "name": "PlayHT",
        "category": ProviderCategory.TTS,
        "supported_models": ["playht-v2"],
        "patterns": [
            r"PlayHT\(",
            r"\.tts\(",
            r"\.generate\(",
            r"play\.ht/api",
        ],
    },
    "sarvam": {
        "name": "Sarvam",
        "category": ProviderCategory.LLM,
        "supported_models": ["sarvam-2b"],
        "patterns": [
            r"Sarvam\(",
            r"\.tts",
            r"\.stt",
            r"api\.sarvam\.ai",
        ],
    },
    "lemonfox": {
        "name": "Lemonfox",
        "category": ProviderCategory.LLM,
        "supported_models": ["lemonfox-tts", "lemonfox-stt"],
        "patterns": [
            r"Lemonfox\(",
            r"\.tts",
            r"\.stt",
        ],
    },
    "judge0": {
        "name": "Judge0",
        "category": ProviderCategory.API,
        "supported_models": ["judge0-ce", "judge0-extra"],
        "patterns": [
            r"judge0",
            r"api\.judge0\.com",
        ],
    },
    "ollama": {
        "name": "Ollama",
        "category": ProviderCategory.LLM,
        "supported_models": ["llama3", "mistral", "phi3"],
        "patterns": [
            r"ollama\.chat",
            r"ollama\.generate",
            r"Ollama\(",
        ],
    },
}


class ProviderDetector:
    """Service to map paid service imports, environment settings, and API invocation patterns."""

    def __init__(self) -> None:
        """Initialize provider detector."""
        logger.debug("ProviderDetector initialized")

    def detect_providers(
        self, ast_index: Any, sdk_info: List[Any], manifest: Any
    ) -> List[Provider]:
        """Detect active providers based on SDKs in manifests and module imports.

        Args:
            ast_index: Compiled ASTIndex.
            sdk_info: SDKInformation list.
            manifest: RepositoryManifest.

        Returns:
            List of detected Provider models.
        """
        detected_providers: Dict[str, Provider] = {}

        # 1. Map from SDK information
        for sdk in sdk_info:
            sdk_name = sdk.sdk_name.lower()
            if sdk_name in PROVIDER_DEFS:
                p_def = PROVIDER_DEFS[sdk_name]
                p_name = p_def["name"]
                if p_name not in detected_providers:
                    detected_providers[p_name] = Provider(
                        provider_name=p_name,
                        category=p_def["category"],
                        sdk=sdk_name,
                        version=sdk.version,
                        pricing_available=True,
                        supported_models=p_def["supported_models"],
                        detected_files=sdk.detected_files.copy(),
                    )

        # 2. Map from Import nodes in ASTIndex
        for imp in ast_index.imports:
            mod_base = imp.module.split(".")[0].lower()
            # Handle both hyphenated library names vs underscores in python imports
            mapped_sdk = None
            if mod_base in PROVIDER_DEFS:
                mapped_sdk = mod_base
            elif mod_base.replace("_", "-") in PROVIDER_DEFS:
                mapped_sdk = mod_base.replace("_", "-")

            if mapped_sdk:
                p_def = PROVIDER_DEFS[mapped_sdk]
                p_name = p_def["name"]
                if p_name not in detected_providers:
                    detected_providers[p_name] = Provider(
                        provider_name=p_name,
                        category=p_def["category"],
                        sdk=mapped_sdk,
                        pricing_available=True,
                        supported_models=p_def["supported_models"],
                        detected_files=[],
                    )
                if imp.file_path not in detected_providers[p_name].detected_files:
                    detected_providers[p_name].detected_files.append(imp.file_path)

        return list(detected_providers.values())

    def _find_containing_function(
        self, line_num: int, functions_in_file: List[Any]
    ) -> Optional[Any]:
        """Determine which function contains the given line number."""
        for fn in functions_in_file:
            if fn.start_line <= line_num <= fn.end_line:
                return fn
        return None

    def _check_indicators(
        self, file_lines: List[str], start_line: int, end_line: int
    ) -> Tuple[bool, bool]:
        """Check if record_event or logger calls are present within a range of lines.

        Args:
            file_lines: Complete file source lines.
            start_line: 1-indexed start line.
            end_line: 1-indexed end line.

        Returns:
            Tuple: (record_event_exists, logger_exists)
        """
        record_event_exists = False
        logger_exists = False

        # Extract lines within range (convert to 0-indexed)
        target_lines = file_lines[start_line - 1 : end_line]

        # Strip inline comments before checking to avoid false positives
        # e.g. "# record_event missing" must not register as a real call
        stripped_lines = []
        for line in target_lines:
            # Remove the comment portion, but handle string literals naively
            hash_idx = line.find("#")
            stripped_lines.append(line[:hash_idx] if hash_idx >= 0 else line)
        scope_text = "".join(stripped_lines)

        if "record_event" in scope_text or "record_api_call" in scope_text:
            record_event_exists = True

        if any(x in scope_text for x in ["logger.", "logging.", "log."]):
            logger_exists = True

        return record_event_exists, logger_exists

    def detect_usages(
        self, ast_index: Any, providers: List[Provider], manifest: Any
    ) -> List[ProviderUsage]:
        """Scan python files for code patterns representing provider invocations.

        Args:
            ast_index: Compiled ASTIndex.
            providers: List of active Providers.
            manifest: RepositoryManifest.

        Returns:
            List of ProviderUsage models.
        """
        usages: List[ProviderUsage] = []
        if not providers:
            return usages

        # Map provider by name for easy lookup
        prov_map = {p.provider_name: p for p in providers}

        # Python files functions lookup
        funcs_by_file: Dict[str, List[Any]] = {}
        for fn in ast_index.functions:
            funcs_by_file.setdefault(fn.file_path, []).append(fn)

        for file_meta in manifest.files:
            if file_meta.language != "Python":
                continue

            # Check if any provider's SDK is associated with this file or if we should scan
            # We will scan all python files to be deterministic and safe
            try:
                with open(
                    file_meta.absolute_path, "r", encoding="utf-8", errors="ignore"
                ) as f:
                    lines = f.readlines()
            except Exception as e:
                logger.warning(
                    "Error reading file %s for usage detection: %s",
                    file_meta.file_path,
                    str(e),
                )
                continue

            file_funcs = funcs_by_file.get(file_meta.file_path, [])

            # Check each line for patterns
            for idx, line in enumerate(lines):
                line_num = idx + 1
                stripped_line = line.strip()
                if not stripped_line or stripped_line.startswith("#"):
                    continue

                for p_sdk, p_def in PROVIDER_DEFS.items():
                    p_name = p_def["name"]
                    if p_name not in prov_map:
                        continue

                    # Match patterns
                    matched = False
                    for pattern in p_def["patterns"]:
                        if re.search(pattern, stripped_line):
                            matched = True
                            break

                    if matched:
                        # Determine containing function
                        fn = self._find_containing_function(line_num, file_funcs)
                        fn_name = fn.name if fn else "Global"

                        # Check record_event and logger indicators
                        if fn:
                            rec_event, log_exists = self._check_indicators(
                                lines, fn.start_line, fn.end_line
                            )
                            # Update AST function properties
                            fn.contains_paid_call = True
                            fn.contains_record_event = rec_event
                            fn.contains_logger = log_exists
                        else:
                            # Module level indicator checks (near the line)
                            rec_event, log_exists = self._check_indicators(
                                lines,
                                max(1, line_num - 5),
                                min(len(lines), line_num + 5),
                            )

                        usage = ProviderUsage(
                            provider=prov_map[p_name],
                            file_path=file_meta.file_path,
                            function_name=fn_name,
                            line_number=line_num,
                            service_type=p_def["category"],
                            sdk_call=stripped_line,
                            record_event_exists=rec_event,
                            logger_exists=log_exists,
                        )
                        usages.append(usage)

                        # Update provider detected files
                        if file_meta.file_path not in prov_map[p_name].detected_files:
                            prov_map[p_name].detected_files.append(file_meta.file_path)

        return usages
