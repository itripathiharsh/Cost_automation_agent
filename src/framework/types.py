"""Framework-wide enums and shared types."""

from enum import Enum


class RepositoryType(str, Enum):
    """Supported repository source types."""

    LOCAL = "Local"
    GIT = "Git"
    GITHUB = "GitHub"
    ZIP = "Zip"


class ProviderCategory(str, Enum):
    """Supported external paid service provider categories."""

    LLM = "LLM"
    STT = "STT"
    TTS = "TTS"
    API = "API"
    EMBEDDINGS = "Embeddings"
    VISION = "Vision"
    OCR = "OCR"


class ExecutionMode(str, Enum):
    """Orchestrator pipeline execution modes."""

    BOOTSTRAP = "Bootstrap"
    INCREMENTAL = "Incremental"
    AUDIT = "Audit"
    PR_REVIEW = "PR_Review"
    DRIFT_DETECTION = "Drift_Detection"
    LEARNING = "Learning"


class RulePriority(str, Enum):
    """Priority levels controlling rule execution order."""

    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class RuleSeverity(str, Enum):
    """Severity levels representing compliance violation impact."""

    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    INFO = "INFO"


class RuleState(str, Enum):
    """Lifecycle states of a governance rule during execution."""

    LOADED = "Loaded"
    WAITING = "Waiting"
    EXECUTING = "Executing"
    PASSED = "Passed"
    FAILED = "Failed"
    SKIPPED = "Skipped"
    COMPLETED = "Completed"


class DependencyType(str, Enum):
    """Types of dependencies between rules."""

    HARD = "HARD"
    SOFT = "SOFT"


class ASTNodeType(str, Enum):
    """Types of syntax tree nodes."""

    FUNCTION = "Function"
    CLASS = "Class"
    IMPORT = "Import"
    SYMBOL = "Symbol"
    VARIABLE = "Variable"
    STATEMENT = "Statement"


class SymbolType(str, Enum):
    """Scope category of symbols."""

    VARIABLE = "Variable"
    FUNCTION = "Function"
    CLASS = "Class"
    PARAMETER = "Parameter"


class CallNodeType(str, Enum):
    """Category of node in call graph execution paths."""

    HANDLER = "Handler"
    HELPER = "Helper"
    SERVICE = "Service"
    PROVIDER = "Provider"


class CallEdgeType(str, Enum):
    """Invocation style mapping call transitions."""

    DIRECT = "Direct"
    ASYNC = "Async"
    CALLBACK = "Callback"


class ComponentStatus(str, Enum):
    """Execution result status for any framework component."""

    SUCCESS = "Success"
    FAILURE = "Failure"
    PARTIAL = "Partial"
    SKIPPED = "Skipped"


class LLMProviderType(str, Enum):
    """Supported LLM backend provider types."""

    CLAUDE = "Claude"
    OPENAI = "OpenAI"
    GEMINI = "Gemini"
    OLLAMA = "Ollama"
    MOCK = "Mock"


class CachePolicy(str, Enum):
    """Cache read/write behaviour policies."""

    ALWAYS = "Always"
    ON_MISS = "OnMiss"
    NEVER = "Never"
    INVALIDATE = "Invalidate"


class ChunkStrategy(str, Enum):
    """Strategy for selecting code to include in an LLM context chunk."""

    FUNCTION_ONLY = "FunctionOnly"
    WITH_HELPERS = "WithHelpers"
    WITH_IMPORTS = "WithImports"
    FULL_CHAIN = "FullChain"
