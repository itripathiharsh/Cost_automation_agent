"""Dependency Analyzer component for mapping package manifests, SDKs, and environments.

Part of the Repository Intelligence Layer (Sprint 2).
"""

import os
import re
from typing import Any, Dict, List, Set

import tomllib

from framework.exceptions import DependencyResolutionError
from framework.interfaces.interfaces import Analyzer
from framework.models.dependency import DependencyInventory, SDKInformation
from framework.utils.logging import setup_logger

logger = setup_logger(__name__)

# Known paid/governed SDKs mapping to categories & providers
SDK_METADATA: dict[str, dict[str, Any]] = {
    "openai": {"provider": "OpenAI", "services": ["LLM", "Vision", "TTS", "STT"]},
    "anthropic": {"provider": "Anthropic", "services": ["LLM", "Vision"]},
    "google-generativeai": {"provider": "Google", "services": ["LLM", "Embeddings"]},
    "google-cloud-videointelligence": {"provider": "Google", "services": ["Vision"]},
    "groq": {"provider": "Groq", "services": ["LLM"]},
    "playht": {"provider": "PlayHT", "services": ["TTS"]},
    "sarvam": {"provider": "Sarvam", "services": ["LLM", "TTS", "STT"]},
    "lemonfox": {"provider": "Lemonfox", "services": ["LLM", "STT", "TTS"]},
    "judge0": {"provider": "Judge0", "services": ["API"]},
    "ollama": {"provider": "Ollama", "services": ["LLM"]},
}

HTTP_CLIENT_LIBS = {"requests", "httpx", "aiohttp", "urllib", "urllib3"}


class DependencyAnalyzer(Analyzer):
    """Component to inspect files for package manager metadata, HTTP clients, and environment variables."""

    def __init__(self) -> None:
        """Initialize dependency analyzer."""
        logger.debug("DependencyAnalyzer initialized")
        self.config: Any = None

    def initialize(self, config: Any) -> None:
        """Initialize analyzer with config.

        Args:
            config: Framework configuration.
        """
        self.config = config

    def validate(self) -> bool:
        """Validate analyzer format output."""
        return True

    def cleanup(self) -> None:
        """Perform cleanup."""
        pass

    def parse_requirements_txt(self, content: str) -> List[SDKInformation]:
        """Parse requirements.txt contents to discover configured package versions.

        Args:
            content: The text file content.

        Returns:
            List of SDKInformation objects.
        """
        sdks = []
        lines = content.splitlines()
        for line in lines:
            line = line.strip()
            if not line or line.startswith("#"):
                continue

            # Standard requirement format: package==version, package>=version, package~=version
            match = re.match(
                r"^([a-zA-Z0-9_\-\[\]]+)(?:[>=<~!]+([a-zA-Z0-9_\-\.\*]+))?", line
            )
            if match:
                pkg_name = match.group(1).lower()
                version = match.group(2) or None

                # Clean package name from extras, e.g. openai[embeddings] -> openai
                pkg_base = re.sub(r"\[.*\]", "", pkg_name).strip()

                sdks.append(
                    SDKInformation(
                        sdk_name=pkg_base,
                        version=version,
                        package_manager="pip",
                        import_style=pkg_base.replace("-", "_"),
                        supported_services=SDK_METADATA.get(pkg_base, {}).get(
                            "services", []
                        ),
                        detected_files=[],
                    )
                )
        return sdks

    def parse_pyproject_toml(self, content: str) -> List[SDKInformation]:
        """Parse pyproject.toml contents to extract dependencies.

        Args:
            content: TOML content.

        Returns:
            List of SDKInformation objects.
        """
        sdks = []
        try:
            parsed = tomllib.loads(content)
        except Exception as e:
            raise DependencyResolutionError(f"Failed to parse pyproject.toml: {str(e)}")

        # Search dependencies under [tool.poetry.dependencies] or [project.dependencies]
        dependencies: Dict[str, Any] = {}

        # 1. Poetry format
        poetry_deps = parsed.get("tool", {}).get("poetry", {}).get("dependencies", {})
        for k, v in poetry_deps.items():
            if k.lower() != "python":
                if isinstance(v, dict):
                    dependencies[k] = v.get("version")
                else:
                    dependencies[k] = str(v)

        # 2. PEP 621 Standard project dependencies format
        project_deps = parsed.get("project", {}).get("dependencies", [])
        if isinstance(project_deps, list):
            for dep in project_deps:
                match = re.match(
                    r"^([a-zA-Z0-9_\-\[\]]+)(?:[>=<~!]+([a-zA-Z0-9_\-\.\*]+))?", dep
                )
                if match:
                    pkg_name = match.group(1).lower()
                    version = match.group(2) or None
                    dependencies[pkg_name] = version

        for pkg, version in dependencies.items():
            pkg_base = re.sub(r"\[.*\]", "", pkg.lower()).strip()
            # Clean caret/tilde constraints in version strings
            clean_ver = version
            if clean_ver:
                clean_ver = re.sub(r"[\^~=><\s]+", "", clean_ver)

            sdks.append(
                SDKInformation(
                    sdk_name=pkg_base,
                    version=clean_ver,
                    package_manager="poetry",
                    import_style=pkg_base.replace("-", "_"),
                    supported_services=SDK_METADATA.get(pkg_base, {}).get(
                        "services", []
                    ),
                    detected_files=[],
                )
            )
        return sdks

    def extract_env_variables(self, code_content: str) -> Set[str]:
        """Parse env variable lookups like os.environ['X'] or os.getenv('X') from python code.

        Args:
            code_content: Python code script.

        Returns:
            Set of environment variable keys found.
        """
        env_vars = set()
        # Regex to capture os.environ["VAR"] / os.environ.get("VAR") / os.getenv("VAR")
        pattern = r"(?:os\.environ(?:\[\s*['\"]|(?:\.get\(\s*['\"])))?os\.getenv\(\s*['\"]([A-Z0-9_]+)['\"]|os\.environ(?:\[\s*['\"]([A-Z0-9_]+)['\"]|(?:\.get\(\s*['\"]([A-Z0-9_]+)['\"]))"
        matches = re.findall(pattern, code_content)
        for match in matches:
            for item in match:
                if item:
                    env_vars.add(item)
        return env_vars

    def execute(self, context: Any) -> DependencyInventory:
        """Scan manifest files and compile dependency inventory.

        Args:
            context: Shared ExecutionContext.

        Returns:
            DependencyInventory.
        """
        logger.info(
            "Executing dependency analysis for repo: %s",
            context.repository_manifest.repository_name,
        )
        sdk_info: List[SDKInformation] = []
        http_clients: Set[str] = set()
        env_vars: Set[str] = set()

        # Parse manifests listed in the scanner files
        for file_meta in context.repository_manifest.files:
            name = os.path.basename(file_meta.file_path)
            if name == "requirements.txt":
                try:
                    with open(
                        file_meta.absolute_path, "r", encoding="utf-8", errors="ignore"
                    ) as f:
                        content = f.read()
                    requirements_sdks = self.parse_requirements_txt(content)
                    for sdk in requirements_sdks:
                        sdk.detected_files.append(file_meta.file_path)
                    sdk_info.extend(requirements_sdks)
                except Exception as e:
                    logger.warning("Error reading requirements.txt: %s", str(e))

            elif name == "pyproject.toml":
                try:
                    with open(
                        file_meta.absolute_path, "r", encoding="utf-8", errors="ignore"
                    ) as f:
                        content = f.read()
                    toml_sdks = self.parse_pyproject_toml(content)
                    for sdk in toml_sdks:
                        sdk.detected_files.append(file_meta.file_path)
                    sdk_info.extend(toml_sdks)
                except Exception as e:
                    logger.warning("Error reading pyproject.toml: %s", str(e))

        # Check imports from ASTIndex for HTTP clients and trace env variables from source files
        if hasattr(context, "ast_index") and context.ast_index:
            for imp in context.ast_index.imports:
                if imp.module in HTTP_CLIENT_LIBS:
                    http_clients.add(imp.module)

            # Look up environment variables in all python files
            for file_meta in context.repository_manifest.files:
                if file_meta.language == "Python":
                    try:
                        with open(
                            file_meta.absolute_path,
                            "r",
                            encoding="utf-8",
                            errors="ignore",
                        ) as f:
                            content = f.read()
                        env_vars.update(self.extract_env_variables(content))
                    except Exception as e:
                        logger.warning(
                            "Error reading file %s for env analysis: %s",
                            file_meta.file_path,
                            str(e),
                        )

        # Avoid duplicates in SDKInformation (e.g. from multiple configs)
        unique_sdks: Dict[str, SDKInformation] = {}
        for sdk in sdk_info:
            if sdk.sdk_name in unique_sdks:
                # Merge detected files
                unique_sdks[sdk.sdk_name].detected_files = sorted(
                    list(
                        set(
                            unique_sdks[sdk.sdk_name].detected_files
                            + sdk.detected_files
                        )
                    )
                )
            else:
                unique_sdks[sdk.sdk_name] = sdk

        inventory = DependencyInventory(
            repository_id=context.repository_manifest.metadata.repository_id,
            providers=[],
            sdk_information=list(unique_sdks.values()),
            http_clients=sorted(list(http_clients)),
            environment_variables=sorted(list(env_vars)),
        )

        # Run provider detection if ASTIndex is available
        if hasattr(context, "ast_index") and context.ast_index:
            from framework.dependency.provider_detector import ProviderDetector

            detector = ProviderDetector()
            providers = detector.detect_providers(
                context.ast_index,
                inventory.sdk_information,
                context.repository_manifest,
            )
            inventory.providers = providers

            usages = detector.detect_usages(
                context.ast_index, providers, context.repository_manifest
            )
            context.runtime_configuration["provider_usages"] = usages

        logger.info(
            "Compiled DependencyInventory. Found %d SDKs, %d HTTP clients, %d env vars, %d providers",
            len(inventory.sdk_information),
            len(inventory.http_clients),
            len(inventory.environment_variables),
            len(inventory.providers),
        )
        return inventory
