# E2E

# **Repository Governance Agent Framework**

## **Vision**

Instead of building a **Cost Instrumentation Agent**, build a **Repository Governance Agent Framework**.

The framework should enforce engineering standards across repositories through pluggable compliance agents.

Today the framework solves:

* Cost Instrumentation

Tomorrow the same framework should support:

* Logging Compliance  
* Security Compliance  
* Metrics Compliance  
* Observability Compliance  
* Feature Flag Compliance  
* Documentation Compliance  
* Audit Compliance

This makes the framework reusable across repositories and organizations.

---

# **Supported Modes**

## **1\. Bootstrap Mode**

Used when the repository has **no instrumentation**.

Responsibilities:

* Scan repository  
* Detect paid providers  
* Detect missing instrumentation  
* Add instrumentation  
* Update helper signatures  
* Update call sites  
* Add pricing entries if required  
* Validate changes  
* Generate migration report

---

## **2\. Incremental Mode**

Used during day-to-day development.

Responsibilities:

* Scan git diff  
* Detect new paid services  
* Add instrumentation only where required  
* Preserve existing implementations  
* Skip already instrumented code

---

## **3\. Audit Mode**

Read-only mode.

Responsibilities:

* Scan repository  
* Detect violations  
* Calculate coverage  
* Generate compliance report  
* Produce suggested patches

---

# **High-Level Architecture**

flowchart TD

Repo \--\> Scanner

Scanner \--\> ASTAnalyzer

ASTAnalyzer \--\> DependencyAnalyzer

DependencyAnalyzer \--\> CallGraphBuilder

CallGraphBuilder \--\> PatternLearningEngine

PatternLearningEngine \--\> ComplianceEngine

ComplianceEngine \--\> GapDetectionEngine

GapDetectionEngine \--\> InstrumentationPlanner

InstrumentationPlanner \--\> ContextPropagationEngine

ContextPropagationEngine \--\> PatchGenerator

PatchGenerator \--\> ValidationEngine

ValidationEngine \--\> ReportGenerator

ReportGenerator \--\> CoverageDashboard

CoverageDashboard \--\> PRReviewAgent

---

# **Core Components**

## **Repository Scanner**

Responsible for understanding the repository.

Supports:

* Local repositories  
* Git repositories  
* GitHub URLs  
* Zip archives

Discovers:

* Languages  
* Frameworks  
* Entry points  
* Folder structure

---

## **AST Analyzer**

The deterministic engine.

Responsibilities:

* Parse Python AST  
* Discover handlers  
* Discover helper functions  
* Build symbol table  
* Detect imports  
* Detect exception blocks  
* Detect response handling

No LLM should be used here.

---

## **Dependency Analyzer**

Detect every external dependency.

Examples:

* OpenAI  
* Claude  
* Gemini  
* Whisper  
* Sarvam  
* Lemonfox  
* Judge0  
* HeyGen  
* PlayHT  
* AWS Textract

Produces the repository's provider inventory.

---

## **Call Graph Builder**

Builds execution flow.

Example

handler()

↓

generate\_questions()

↓

generate\_prompt()

↓

OpenAI

↓

record\_event()

This becomes the source of truth for context propagation.

---

## **Pattern Learning Engine**

One of the most important modules.

Instead of hardcoding conventions, the agent learns existing repository patterns.

Example:

Repository already uses

feature\_name="question\_generation\_ai"  
use\_case="interview"  
user\_id=token

The agent automatically adopts those conventions.

It should also learn:

* naming conventions  
* logger patterns  
* helper naming  
* provider aliases  
* response handling styles

---

## **Paid Service Detector**

Detects every paid external provider.

Supported categories:

| Category | Examples |
| ----- | ----- |
| LLM | GPT, Claude, Gemini |
| STT | Whisper, Lemonfox |
| TTS | Sarvam, PlayHT |
| API | Judge0, HeyGen |
| Embeddings | OpenAI Embeddings |
| Vision | GPT Vision |
| OCR | Textract |

No LLM required.

---

# **Compliance Engine**

This is the heart of the framework.

Every governance module contributes rules.

Examples:

Cost Rules

* Logging Rules  
* Security Rules  
* Metrics Rules  
* Tracing Rules

Rules become machine-readable.

Example

{  
  "rule\_id": "LLM\_001",  
  "severity": "HIGH",  
  "check": "paid\_call\_without\_record\_event"  
}

---

# **Gap Detection Engine**

Detects violations.

Examples:

* Missing record\_event  
* Missing latency  
* Missing failure reporting  
* Missing logger  
* Missing pricing  
* Missing feature name  
* Missing helper propagation  
* Incorrect service\_type

Produces only findings.

No modifications.

---

# **Instrumentation Planner**

Creates the modification plan.

Determines:

* where to insert record\_event  
* success path  
* failure path  
* timers  
* imports  
* helper propagation  
* pricing updates

Still no code changes.

---

# **Context Propagation Engine**

The hardest part of the system.

Automatically updates:

* helper signatures  
* helper call sites  
* func\_name propagation  
* token propagation  
* user\_id propagation

Example

Before

handler()

↓

helper()

↓

OpenAI

After

handler(func\_name)

↓

helper(func\_name, token)

↓

record\_event(...)

Every call site must be updated safely.

---

# **Patch Generator**

Actually modifies the repository.

Supported operations:

* add imports  
* add timers  
* add record\_event  
* add logger  
* add failure event  
* update helper signatures  
* update helper call sites  
* update pricing  
* preserve formatting

---

# **Validation Engine**

Runs after modifications.

Checks:

* Syntax  
* Imports  
* AST validity  
* Type validation  
* Duplicate instrumentation  
* Missing call site updates  
* Broken helper signatures

Example

python \-m py\_compile

---

# **Report Generator**

Produces reports like

Files scanned          : 326

Paid calls detected    : 74

Already instrumented   : 58

New instrumentation    : 16

Files modified         : 21

Coverage               : 94%

Also generates remaining manual review items.

---

# **Hybrid AI Architecture**

The framework should always be **AST-first**.

LLM is only used when deterministic analysis cannot infer business semantics.

flowchart TD

Repository

↓

AST Scan

↓

Provider Detection

↓

Need Business Semantics?

↓

No \---------------------\> Generate Patch

↓

Yes

↓

Extract Local Context

↓

LLM Classification

↓

Generate Patch

---

# **LLM Strategy**

Never send an entire file.

Instead send:

* file path  
* function name  
* parent handler  
* folder  
* 30–100 lines around the paid call

Claude infers:

* feature\_name  
* use\_case  
* provider  
* service\_type

Returns

{  
  "feature\_name":"question\_generation\_ai",  
  "use\_case":"interview",  
  "provider":"openai",  
  "confidence":0.98  
}

---

# **Confidence-Based Automation**

If

confidence \> 0.90

Automatically apply changes.

Otherwise

* ask developer  
* generate recommendation  
* skip automatic patch if unresolved

---

# **Semantic Cache**

Avoid repeated LLM calls.

Example

{  
  "file":"interview/question\_generation.py",  
  "function":"generate\_questions",  
  "feature\_name":"question\_generation\_ai",  
  "use\_case":"interview"  
}

If unchanged:

* No LLM call  
* Reuse cached semantics

---

# **Cost Optimization Strategy**

Only semantic classification should use the LLM.

Everything else remains deterministic.

| Task | Engine |
| ----- | ----- |
| Repository Scan | AST |
| Dependency Detection | AST |
| Call Graph | AST |
| Provider Detection | AST |
| Context Propagation | AST |
| Patch Generation | AST |
| Validation | AST |
| feature\_name | Claude |
| use\_case | Claude |

This keeps token usage extremely low.

---

# **Repository Knowledge Base**

Nothing should be hardcoded.

Configuration example

instrumentation:  
  function: record\_event

logging:  
  success\_pattern: "\[COST\]\[SUCCESS\]"  
  failure\_pattern: "\[COST\]\[FAILED\]"

service\_types:  
  \- LLM  
  \- STT  
  \- TTS  
  \- API

Changing configuration should allow the same framework to work for completely different repositories.

---

# **Multi-Agent Architecture**

flowchart TD

Orchestrator

Orchestrator \--\> RepositoryScanner

Orchestrator \--\> ASTAnalyzer

Orchestrator \--\> DependencyAnalyzer

Orchestrator \--\> CallGraphBuilder

Orchestrator \--\> PatternLearningEngine

Orchestrator \--\> PaidServiceDetector

Orchestrator \--\> ComplianceEngine

Orchestrator \--\> GapDetectionEngine

Orchestrator \--\> InstrumentationPlanner

Orchestrator \--\> ContextPropagationEngine

Orchestrator \--\> PatchGenerator

Orchestrator \--\> ValidationEngine

Orchestrator \--\> ReportGenerator

Orchestrator \--\> CoverageDashboard

Orchestrator \--\> PRReviewAgent

---

# Modes

![][image1]

---

# **Repository Governance Agent Modes**

The Repository Governance Agent operates in different modes depending on the repository state and developer workflow.

---

# **1\. Bootstrap Mode (Initial Repository Instrumentation)**

## **Purpose**

Bootstrap Mode is used when introducing the governance framework into a repository for the first time.

The repository may contain hundreds of existing features with little or no instrumentation.

The objective is to automatically migrate the entire repository to the required compliance standard.

---

## **Input**

* Repository  
* Governance Rules  
* Pricing Configuration  
* Feature Taxonomy  
* Compliance Configuration

---

## **Responsibilities**

* Scan entire repository  
* Detect all paid external providers  
* Detect all existing instrumentation  
* Detect missing instrumentation  
* Learn repository conventions  
* Add missing instrumentation  
* Propagate required context  
* Update helper signatures  
* Update all call sites  
* Validate generated patches  
* Produce migration report

---

## **Output**

* Fully instrumented repository  
* Validation report  
* Coverage report  
* Migration summary

---

## **Typical Use Case**

* New project onboarding  
* Legacy repository migration  
* First-time compliance rollout

---

![][image2]

# **2\. Incremental Mode (Feature Development)**

## **Purpose**

Incremental Mode runs during normal development.

Instead of scanning the entire repository, it only analyzes newly added or modified code.

---

## **Input**

* Git Diff  
* Changed Files  
* Pull Request

---

## **Responsibilities**

* Detect newly added paid service calls  
* Detect modifications to existing instrumentation  
* Add missing instrumentation  
* Preserve existing implementations  
* Avoid duplicate instrumentation  
* Validate modified files only

---

## **Output**

* Updated files  
* Patch summary  
* Compliance report for changed code

---

## **Typical Use Case**

* Daily feature development  
* Pull Requests  
* Sprint work

---

![][image3]

# **3\. Audit Mode (Read-Only Compliance)**

## **Purpose**

Audit Mode performs repository-wide compliance analysis without modifying code.

It is intended for reporting, governance, and CI/CD validation.

---

## **Input**

* Repository

---

## **Responsibilities**

* Scan repository  
* Detect compliance violations  
* Detect missing instrumentation  
* Detect missing pricing  
* Detect missing logging  
* Detect invalid feature names  
* Calculate repository coverage  
* Generate recommendations

---

## **Output**

* Compliance Report  
* Repository Health Report  
* Coverage Metrics  
* Suggested Fixes

---

## **Typical Use Case**

* CI/CD  
* Weekly audits  
* Engineering reviews

---

![][image4]

# **4\. PR Review Mode**

## **Purpose**

PR Review Mode validates new changes before they are merged.

Only the code introduced in the Pull Request is analyzed.

---

## **Input**

* Pull Request  
* Git Diff

---

## **Responsibilities**

* Detect new paid API calls  
* Verify instrumentation  
* Verify logging  
* Verify pricing  
* Verify helper propagation  
* Suggest patches  
* Leave review comments

---

## **Output**

* PR Comments  
* Suggested Fixes  
* Compliance Status

---

## **Typical Use Case**

* GitHub Actions  
* GitLab CI  
* Azure DevOps

---

# **5\. Drift Detection Mode**

## **Purpose**

Ensures repository compliance does not degrade over time.

Periodically scans the repository and compares the current state against previous scans.

---

## **Input**

* Repository  
* Previous Repository Snapshot

---

## **Responsibilities**

* Detect new files  
* Detect removed instrumentation  
* Detect coverage changes  
* Detect newly introduced violations  
* Generate trend reports

---

## **Output**

* Drift Report  
* Coverage Trend  
* Newly Introduced Violations

---

## **Typical Use Case**

* Weekly scheduled jobs  
* Nightly repository scans  
* Compliance monitoring

---

# **6\. Learning Mode**

## **Purpose**

Learns repository-specific conventions instead of relying on hardcoded assumptions.

This mode builds the repository knowledge base used by other modes.

---

## **Input**

* Existing Repository

---

## **Responsibilities**

* Learn feature naming patterns  
* Learn use cases  
* Learn helper patterns  
* Learn logging conventions  
* Learn provider mappings  
* Build semantic cache

---

## **Output**

* Repository Knowledge Base  
* Semantic Cache  
* Convention Profile

---

## **Typical Use Case**

* Initial onboarding  
* Large repositories  
* Multi-team projects

---

# **Mode Selection Flow**

flowchart TD

Start \--\> RepositoryState

RepositoryState \--\>|New Repository| Bootstrap

RepositoryState \--\>|Existing Repository| Existing

Existing \--\> GitDiffAvailable

GitDiffAvailable \--\>|Yes| Incremental

GitDiffAvailable \--\>|No| Audit

Audit \--\> ScheduledScan

ScheduledScan \--\>|Yes| DriftDetection

Incremental \--\> PullRequest

PullRequest \--\>|Yes| PRReview

Bootstrap \--\> LearningMode

Incremental \--\> LearningMode

Audit \--\> LearningMode

---

## **Summary**

| Mode | Modifies Code | Scope | Primary Use Case |
| ----- | ----- | ----- | ----- |
| Bootstrap | ✅ | Entire Repository | Initial Migration |
| Incremental | ✅ | Changed Files | Daily Development |
| Audit | ❌ | Entire Repository | Compliance Reporting |
| PR Review | ❌ (suggests patches) | Pull Request | Code Review |
| Drift Detection | ❌ | Entire Repository | Scheduled Monitoring |
| Learning | ❌ | Entire Repository | Learn Repository Conventions |

---

### **One recommendation**

I would make **Learning Mode** run automatically before every other mode (or keep its knowledge cached), because every repository has different conventions. The better the agent understands the repository first, the fewer LLM calls it needs later and the more accurate its instrumentation becomes. This is what will make your framework much more robust than a rule-based tool.

# Component 1 — Repository Scanner

# **Component 1 — Repository Scanner**

## **Purpose**

The Repository Scanner is the **entry point** of the entire framework.

Its job is **not to understand code**, but to understand the repository itself.

Think of it as the agent's "eyes."

---

## **Responsibilities**

### **1\. Repository Discovery**

Accepts multiple repository sources:

* Local Folder  
* Git Repository  
* GitHub URL  
* Zip Archive

Example

/InterviewGod-BE

↓

Creates internal workspace.

---

### **2\. Repository Structure Analysis**

Discovers

* root/  
* ai-interview/  
* ai-assessment/  
* utils/  
* sqs/  
* evaluation/  
* call\_screening/

...

Stores

* Folder Tree  
* Depth  
* Package Structure  
* Module Hierarchy

---

### **3\. Language Detection**

Detect

* Python  
* JavaScript  
* TypeScript  
* Go  
* Java  
* Rust

Although v1 will support Python only.

---

### **4\. Framework Detection**

Automatically detect

* FastAPI  
* Flask  
* Django  
* AWS Lambda  
* Celery  
* LangChain  
* LlamaIndex

This helps later components understand architecture.

---

### **5\. Configuration Discovery**

* Automatically detect  
* requirements.txt  
* pyproject.toml  
* setup.py  
* Dockerfile  
* .env.example  
* .github/  
* Makefile

Useful for dependency resolution.

---

### **6\. Entry Point Discovery**

Locate

* app.py  
* main.py  
* lambda\_handler.py  
* handler.py  
* server.py  
* manage.py

These become starting points for call graph generation.

---

### **7\. Ignore Rules**

Skip

* venv/  
* .git/  
* node\_modules/  
* \_\_pycache\_\_/  
* build/  
* dist/  
* tests/  
* migrations/

Should be configurable.

---

### **8\. Repository Metadata**

Generate

{  
  "language":"Python",  
  "framework":"FastAPI",  
  "entry\_points":\[...\],  
  "python\_files":327,  
  "folders":41  
}

---

## **Output**

Produces the **Repository Manifest**

Every downstream component consumes this.

---

# Component 2 — AST Analyzer

# **Updated Component 2 — AST Analyzer**

## **Purpose**

The AST Analyzer is the deterministic code analysis engine of the framework.

Its responsibility is to convert source code into a structured, machine-understandable representation that every downstream component can consume.

Unlike an LLM, the AST Analyzer performs static analysis with complete determinism and zero hallucinations.

It becomes the **source of truth** for repository analysis.

---

## **Technology**

The framework should use a hybrid parsing strategy.

### **Tree-sitter**

Used for:

* Repository-wide scanning  
* Fast incremental parsing  
* Cross-language support  
* Building repository indexes  
* Detecting changed files

Tree-sitter is extremely fast and ideal for large repositories because only modified files need to be reparsed.

---

### **LibCST**

Used for:

* Deep Python analysis  
* Precise syntax tree generation  
* Position-aware analysis  
* Preparing files for code rewriting

Unlike Python AST, LibCST preserves:

* Comments  
* Whitespace  
* Formatting  
* Import ordering

This makes it suitable for safe code modification later in the pipeline.

---

## **Responsibilities**

### **Parse Every Source File**

Generate syntax trees for every supported file.

---

### **Extract Repository Symbols**

Identify:

* Functions  
* Classes  
* Methods  
* Imports  
* Variables  
* Assignments  
* Return Statements  
* Exception Blocks  
* Context Managers  
* Decorators

---

### **Build Symbol Index**

Create searchable indexes for:

* Function Definitions  
* Class Definitions  
* Imports  
* Variables  
* Exception Blocks  
* Decorators

---

### **Build AST Graph**

Instead of storing raw text,

store structured nodes.

Example

Function

↓

Parameters

↓

Body

↓

Function Calls

↓

Return Statements

This graph becomes the foundation for later analysis.

---

### **Detect Code Relationships**

Identify:

* Parent class  
* Parent function  
* Nested functions  
* Imported symbols  
* Local variable scope  
* Global variable scope

---

### **Detect Structural Changes**

Support incremental analysis.

Only modified files should be reparsed during Incremental Mode.

---

### **Provide Position Metadata**

Every discovered node should include:

* File  
* Line Number  
* Column  
* Parent Node  
* Scope

This enables precise patch generation.

---

## **Design Principles**

* Fully deterministic  
* No LLM usage  
* Incremental parsing support  
* Language-agnostic scanning through Tree-sitter  
* Python-specific deep analysis through LibCST

---

## **Output**

Produces:

* AST Index  
* Symbol Index  
* Import Index  
* Function Index  
* Position Metadata  
* Repository Syntax Graph

---

# Component 3 — Dependency Analyzer

# **Component 3 — Dependency Analyzer**

## **Purpose**

Understand **external dependencies**, especially paid services.

---

## **Responsibilities**

### **Library Detection**

Example

* OpenAI  
* Anthropic  
* Google AI  
* Groq  
* Whisper  
* Sarvam  
* PlayHT  
* Judge0  
* requests  
* httpx

---

### **SDK Version Detection**

Example

* OpenAI v1  
* LangChain  
* LiteLLM  
* Instructor

Different SDKs require different instrumentation.

---

### **Client Detection**

Example

* client \= OpenAI()  
* anthropic.Client()  
* genai.Client()

---

### **External API Detection**

Example

* requests.post()  
* requests.get()  
* httpx.AsyncClient()  
* aiohttp

Not every API uses SDKs.

---

### **Environment Variable Detection**

Discover

* OPENAI\_API\_KEY  
* ANTHROPIC\_API\_KEY  
* SARVAM\_API\_KEY

Helps infer providers.

---

### **Provider Inventory**

Output

* OpenAI  
* Anthropic  
* Google  
* Judge0  
* Sarvam  
* Lemonfox

---

### **Internal Dependency Graph**

Determine

Which modules depend on

* OpenAI  
* Gemini  
* Claude

---

## **Output**

* Provider Inventory  
* Dependency Graph  
* SDK Versions  
* External APIs

# Component 4 — Call Graph Builder

# **Component 4 — Call Graph Builder**

## **Purpose**

This is probably the most important component.

It understands —-\> **who calls whom.**

Without this, helper propagation is impossible.

---

## **Responsibilities**

### **Build Function Graph**

Example

handler()

↓

generate\_questions()

↓

call\_openai()

↓

record\_event()

---

### **Detect Parent Handler**

Determine

Which handler owns —\> generate\_questions()

Very important because

* func\_name  
* token  
* user\_id

usually originate here.

---

### **Helper Chain Discovery**

Example

handler()

↓

helperA()

↓

helperB()

↓

helperC()

↓

OpenAI

The agent must know the complete chain.

---

### **Cross File Linking**

Example

handler.py

↓

utils.py

↓

openai.py

Even if functions are spread across files.

---

### **Context Origin Detection**

Determine

* Where token comes from  
* Where func\_name comes from  
* Where user\_id comes from

Later used by Context Propagation Engine.

---

### **Multiple Call Paths**

Example

handler()

├── generate()

├── summarize()

└── evaluate()

Each branch analyzed independently.

---

### **Recursion Protection**

Prevent infinite graph traversal.

---

### **Call Graph Storage**

Stores

Caller

↓

Callee

↓

Provider

↓

Return

---

## **Output**

Produces

* Complete Repository Call Graph  
* Helper Graph  
* Handler Graph  
* Execution Graph  
* Context Flow Graph

---

# Component 5 — Pattern Learning Engine

# **Updated Component 5 — Pattern Learning Engine**

## **Purpose**

The Pattern Learning Engine learns **repository conventions**, not repository mistakes.

Its objective is to understand how a repository is organized so that generated code naturally follows existing conventions.

It must **never learn compliance violations** or incorrect implementations.

---

## **Responsibilities**

### **Learn Naming Conventions**

Learn existing conventions such as:

* feature\_name  
* use\_case  
* module naming  
* file naming  
* helper naming

Example

question\_generation\_ai

resume\_parser

candidate\_feedback

---

### **Learn Business Taxonomy**

Understand repository domains.

Example

interview

assessment

resume

call\_screening

coding

This allows future features to inherit existing business semantics.

---

### **Learn Helper Patterns**

Understand common helper structures.

Example

call\_openai()

transcribe\_audio()

generate\_questions()

evaluate\_answer()

---

### **Learn Context Patterns**

Identify commonly propagated context.

Example

func\_name

token

user\_id

request\_id

session\_id

The Context Propagation Engine later reuses this information.

---

### **Learn Logging Conventions**

Understand repository logging style.

Example

logger.info()

logger.error()

structured logging

CloudWatch formatting

This helps generated code remain consistent.

---

### **Build Semantic Cache**

Store previously learned business decisions.

Example

Function

↓

Feature Name

↓

Use Case

↓

Confidence

↓

Last Updated

Future runs reuse this cache instead of invoking the LLM again.

---

### **Cross-Repository Learning (Future)**

Support optional shared knowledge across repositories.

Example

Repositories using Interview AI commonly reuse:

* question\_generation\_ai  
* answer\_evaluation  
* interview\_feedback

This should remain optional to avoid leaking project-specific conventions.

---

## **What It Must Never Learn**

The Pattern Learning Engine must **never** learn:

* Missing record\_event implementations  
* Incorrect instrumentation  
* Missing logging  
* Incorrect helper propagation  
* Broken compliance patterns

Compliance is enforced only by the Compliance Engine.

Pattern Learning only learns repository conventions.

---

## **Design Principles**

* Repository convention learning only  
* No compliance learning  
* Cached semantic decisions  
* Repository-specific by default  
* Cross-repository learning optional

---

## **Output**

Produces:

* Repository Convention Profile  
* Naming Dictionary  
* Business Taxonomy  
* Semantic Cache  
* Con  
* text Dictionary

---

# Component 6 — Paid Service Detector

# **Component 6 — Paid Service Detector**

## **Purpose**

Identify every paid external service that requires governance.

This component determines **what needs instrumentation**.

---

## **Responsibilities**

### **SDK Detection**

Detect

* OpenAI()  
* Anthropic()  
* GenerativeModel()  
* Groq()  
* Whisper()

---

### **HTTP API Detection**

Many repositories use

* requests.post()  
* httpx.post()  
* aiohttp

instead of SDKs.

The detector should identify provider endpoints.

---

### **Service Classification**

Classify providers into

| Category | Examples |
| ----- | ----- |
| LLM | OpenAI, Claude, Gemini |
| STT | Whisper, Lemonfox |
| TTS | Sarvam, PlayHT |
| API | Judge0, HeyGen |
| Vision | GPT Vision |
| Embeddings | OpenAI Embeddings |
| OCR | Textract |

---

### **Response Pattern Detection**

Understand response structure.

Example

* response.usage  
* response.text  
* response.audio  
* response.output

This helps later instrumentation.

---

### **Pricing Validation**

Compare detected providers with pricing configuration.

Example

Provider Found

↓

Pricing Missing

↓

Raise Compliance Issue

---

### **Duplicate Detection**

If multiple wrappers call the same provider

* call\_openai()  
* generate()  
* ask\_llm()

The detector should recognise they all use OpenAI.

---

## **Output**

Produces

* Provider Inventory  
* Paid Call Inventory  
* Service Classification  
* Pricing Coverage

---

# Component 7 — Compliance Engine

# **Updated Component 7 — Compliance Engine**

## **Purpose**

The Compliance Engine is the decision engine of the Repository Governance Framework.

Its responsibility is to evaluate the repository against governance rules and determine whether the repository complies with the configured standards.

It never modifies code.

It only evaluates compliance.

---

## **Core Design**

The Compliance Engine is **rule-driven**, not hardcoded.

All governance rules are loaded from external configuration.

Example

Cost Rules

Logging Rules

Security Rules

Metrics Rules

Tracing Rules

Each governance module contributes its own rule set.

---

## **Rule Dependency Engine**

The Compliance Engine executes rules using a **Directed Acyclic Graph (DAG)** rather than a flat rule list.

Each rule becomes a node.

Dependencies define execution order.

Example

Paid Call

↓

COST\_001

↓

LOG\_001

↓

METRIC\_001

Logging rules execute only if Cost rules are applicable.

---

## **Rule Types**

### **Hard Dependency**

The child rule cannot execute unless the parent rule succeeds.

Example

LOG\_001

depends\_on

↓

COST\_001

If COST\_001 never executes,

LOG\_001 is skipped.

---

### **Soft Dependency**

The child rule can execute independently,

but may inherit context from its parent.

Useful for future governance modules.

---

## **Context Inheritance**

Rules may inherit context discovered by previous rules.

Example

Paid Call

↓

record\_event

↓

Logger Rule

↓

Reuse provider

Reuse feature\_name

Reuse function location

This prevents duplicate analysis.

---

## **Responsibilities**

### **Load Governance Rules**

Load all enabled governance plugins.

Example

Cost

Logging

Security

Metrics

---

### **Build Rule Graph**

Construct the dependency DAG.

Validate:

* Circular dependencies  
* Missing rules  
* Invalid dependency references

---

### **Execute Rules**

Perform topological execution.

Only execute rules whose dependencies are satisfied.

---

### **Evaluate Compliance**

Verify:

* record\_event  
* logging  
* latency  
* pricing  
* helper propagation  
* feature\_name  
* use\_case  
* service\_type

Each governance plugin contributes additional checks.

---

### **Assign Severity**

Example

Critical

High

Medium

Low

Info

Severity determines later automation.

---

### **Repository Compliance Score**

Generate repository health metrics.

Example

Cost Compliance

97%

Logging

100%

Overall

95%

---

### **Extensible Rule Engine**

New governance modules should require only:

* Plugin  
* Rule File

No changes to framework logic.

---

## **Design Principles**

* Configuration-driven  
* Plugin-based  
* Dependency-aware  
* Context-aware  
* Fully deterministic  
* No hardcoded governance logic

---

## **Output**

Produces:

* Compliance Results  
* Rule Execution Graph  
* Repository Compliance Score  
* Violation List  
* Rule Dependency Graph  
* Context Map  
* Execution Trace

# Component 8 — Gap Detection Engine

# **Component 8 — Gap Detection Engine**

## **Purpose**

The Gap Detection Engine converts compliance failures into actionable work items.

Think of it as the bridge between **analysis** and **code generation**.

---

## **Responsibilities**

### **Missing Instrumentation Detection**

Example

client.chat.completions.create()

↓

No record\_event

↓

Gap created

---

### **Missing Context Detection**

Determine

* func\_name missing  
* token missing  
* user\_id missing

---

### **Missing Helper Propagation**

Example

handler

↓

helper

↓

OpenAI

Helper lacks

func\_name

Gap recorded.

---

### **Missing Pricing Detection**

Provider exists

↓

No pricing configuration

↓

Gap created

---

### **Missing Logging Detection**

Success path

↓

No success logger

Failure path

↓

No failure logger

---

### **Duplicate Instrumentation Detection**

Detect

* record\_event()

for the same provider call.

---

### **Gap Prioritization**

Prioritize

HIGH

↓

Instrumentation

↓

MEDIUM

↓

Logging

↓

LOW

↓

Naming

---

### **Patch Planning Metadata**

Each gap should include

{  
  "file":"question\_generator.py",  
  "line":142,  
  "rule":"LLM\_001",  
  "recommended\_action":"Insert record\_event after provider response",  
  "confidence":0.97  
}

This becomes the direct input to the Instrumentation Planner.

---

## **Output**

Produces

* Gap Report  
* Prioritized Fix List  
* Patch Metadata  
* Developer Review Queue

---

# Component 9 — Instrumentation Planner

**Component 9 — Instrumentation Planner**

## **Purpose**

The Instrumentation Planner converts detected gaps into a concrete implementation plan.

It decides **what modifications are required** but does not modify code.

Think of it as an architect that creates a blueprint before construction begins.

---

## **Responsibilities**

### **Analyze Gap Reports**

Receives gaps from the Gap Detection Engine.

Example

* Missing record\_event  
* Missing logger  
* Missing helper propagation  
* Missing pricing

---

### **Build Modification Plan**

Determine exactly what changes are required.

Example

* ✓ Add import  
* ✓ Add timer  
* ✓ Add record\_event  
* ✓ Add logger  
* ✓ Update helper signature  
* ✓ Update helper callsites  
* ✓ Update pricing  
* ✓ Add failure instrumentation

---

### **Determine Insertion Points**

Identify where instrumentation should be inserted.

Example

response \= client.chat.completions.create()

↓

Insert timer before call

↓

Insert success record\_event after response

↓

Insert failure record\_event inside except block

---

### **Plan Context Requirements**

Determine required parameters.

Example

* Need func\_name  
* Need token  
* Need user\_id  
* Need latency  
* Need response usage

---

### **LLM Semantic Planning**

If required, send only local context (30–100 LOC) to the LLM to determine:

* feature\_name  
* use\_case  
* provider  
* service\_type

Reuse semantic cache whenever possible.

---

### **Create Patch Blueprint**

Generate a structured modification plan.

Example

{  
  "file":"question\_generator.py",  
  "operations":\[  
      "add\_import",  
      "add\_timer",  
      "insert\_record\_event",  
      "update\_helper\_signature"  
  \]  
}

---

## **Output**

Produces

* Instrumentation Plan  
* Patch Blueprint  
* Required Context  
* Required Helper Updates

---

# Component 10 — Context Propagation Engine

# **Component 10 — Context Propagation Engine**

## **Purpose**

Automatically propagate required context through helper chains without breaking existing functionality.

This is the most complex component in the framework.

---

## **Responsibilities**

### **Detect Context Origin**

Determine where required variables originate.

Example

func\_name

↓

handler

token

↓

API request

user\_id

↓

JWT

---

### **Trace Helper Chain**

Example

handler()

↓

helperA()

↓

helperB()

↓

helperC()

↓

OpenAI

The engine understands the complete path.

---

### **Update Helper Signatures**

Before

def helper(prompt):

After

def helper(  
    prompt,  
    func\_name,  
    token  
):

---

### **Update Every Call Site**

Before

helper(prompt)

After

helper(  
    prompt,  
    func\_name=func\_name,  
    token=token  
)

Every caller must be updated automatically.

---

### **Preserve Compatibility**

Avoid unnecessary changes.

Rules

* Prefer keyword arguments  
* Do not rename existing variables  
* Do not modify unrelated functions

---

### **Multi-Level Propagation**

Support deep helper chains.

Example

Handler

↓

Helper A

↓

Helper B

↓

Helper C

↓

Provider

Context should flow across every level.

---

### **Detect Impossible Propagation**

If context cannot be propagated safely,

Create manual review task instead of generating incorrect code.

---

## **Output**

Produces

* Updated Context Graph  
* Updated Helper Signatures  
* Updated Call Sites  
* Manual Review Items

---

# Component 11 — Patch Generator

# **Updated Component 11 — Patch Generator**

## **Purpose**

The Patch Generator is responsible for converting the approved Instrumentation Plan into production-ready source code modifications.

It is the **only component** in the framework that directly modifies repository files.

All modifications are deterministic and generated using LibCST transformers to preserve formatting, comments, and coding style.

---

## **Technology**

The Patch Generator should use **LibCST Transformers** for all Python code modifications.

Reasons:

* Preserves formatting  
* Preserves comments  
* Preserves import ordering  
* Produces minimal Git diffs  
* Safe for production repositories

---

## **Responsibilities**

### **Apply Planned Modifications**

Supported operations include:

* Add imports  
* Add record\_event  
* Add timers  
* Add success/failure logging  
* Add failure instrumentation  
* Update helper signatures  
* Update helper call sites  
* Update pricing configuration  
* Apply rule-specific patches

---

### **Preserve Repository Style**

Generated code should follow existing repository conventions.

Preserve:

* Formatting  
* Naming conventions  
* Import ordering  
* Comments  
* Blank lines

Generated code should appear handwritten.

---

### **Multi-File Patch Generation**

Some modifications require changes across multiple files.

Example

handler.py  
      ↓  
helper.py  
      ↓  
pricing.py

The Patch Generator should produce all related changes as a single patch.

---

### **Idempotent Patch Generation**

Running the Patch Generator multiple times should never create duplicate modifications.

Examples:

* Duplicate record\_event  
* Duplicate loggers  
* Duplicate imports  
* Duplicate timers

The generator must detect existing implementations before applying patches.

---

### **Conflict Resolution**

Multiple governance plugins may attempt to modify the same function.

Example

Cost Plugin

↓

Logging Plugin

↓

Metrics Plugin

Instead of applying patches sequentially,

the Patch Generator should merge compatible modifications before writing code.

If conflicts cannot be resolved safely,

generate a manual review task.

---

### **Atomic Patch Application**

Repository modifications should be transactional.

If any required patch fails,

rollback all generated changes.

---

### **Generate Git-Friendly Diff**

Output clean Git diffs for review.

Example

\+ record\_event(...)

\+ logger.info(...)

\+ latency \= ...

---

## **Design Principles**

* LibCST-based rewriting  
* Deterministic  
* Idempotent  
* Conflict-aware  
* Formatting-preserving  
* Atomic modifications

---

## **Output**

Produces:

* Modified Repository  
* Git Diff  
* Patch Summary  
* Changed Files  
* Conflict Report  
* Manual Review Queue

---

# Component 12 — Validation Engine

# **Updated Component 12 — Validation Engine**

## **Purpose**

The Validation Engine acts as the quality gate of the Repository Governance Framework.

Its responsibility is to verify that generated patches are syntactically correct, semantically valid, compliant with governance rules, and safe to merge.

No patch should reach developers without passing validation.

---

## **Responsibilities**

### **Syntax Validation**

Verify all modified files compile successfully.

Example

python \-m py\_compile

---

### **AST Validation**

Rebuild the AST after modifications.

Verify:

* Valid syntax  
* Valid function definitions  
* Valid imports  
* Valid scopes

---

### **Import Validation**

Ensure:

* No missing imports  
* No unused imports (optional)  
* No circular imports introduced

---

### **Context Validation**

Verify helper propagation.

Example

Helper Signature Updated

↓

Every Call Site Updated

↓

PASS

Ensure propagated parameters match across the repository.

---

### **Duplicate Validation**

Ensure no duplicate:

* record\_event  
* loggers  
* timers  
* imports

---

### **Idempotency Validation**

Run the Patch Generator a second time.

Expected result:

Repository Already Compliant

↓

No Additional Changes Generated

This guarantees safe repeated execution.

---

### **Compliance Revalidation**

Execute the Compliance Engine again.

Expected:

Violations Before

18

↓

Violations After

0

---

### **Runtime Validation (Optional)**

Future capability:

* Import modified modules  
* Execute lightweight unit tests  
* Execute repository health checks

---

### **Confidence Validation**

If generated patches fall below the configured confidence threshold,

mark them for manual review instead of automatic merge.

---

## **Design Principles**

* Deterministic  
* Repeatable  
* Idempotent  
* Compliance-first  
* Fail-fast

---

## **Output**

Produces:

* Validation Report  
* Compliance Report  
* Remaining Violations  
* Merge Recommendation  
* Manual Review Queue

---

# Component 13 — Report Generator

# **Updated Component 13 — Report Generator**

## **Purpose**

The Report Generator converts all framework outputs into structured reports for developers, reviewers, engineering managers, and CI/CD systems.

It serves as the communication layer of the framework.

---

## **Responsibilities**

### **Generate Human-Readable Reports**

Examples:

* Migration Report  
* Compliance Report  
* Validation Report  
* Repository Health Report  
* Manual Review Report

Formats:

* Markdown  
* HTML  
* PDF (Future)

---

### **Generate Machine-Readable Reports**

Generate reports for automation.

Supported formats:

* JSON  
* SARIF (for GitHub Code Scanning)  
* CI/CD artifacts

This enables direct integration with GitHub, GitLab, Azure DevOps, and other platforms.

---

### **Repository Summary**

Example

Files Scanned: 327

Paid Calls: 74

Already Instrumented: 58

New Instrumentation: 16

Coverage: 95%

---

### **Patch Summary**

Generate:

* Files Modified  
* Rules Applied  
* Plugins Executed  
* Conflicts Resolved  
* Manual Reviews Required

---

### **Validation Summary**

Display:

* Syntax Status  
* Compliance Status  
* Validation Results  
* Confidence Score

---

### **Rule Execution Summary**

Generate execution trace.

Example

Cost Rules

↓

Logging Rules

↓

Metrics Rules

↓

Completed

Useful for debugging governance workflows.

---

### **Manual Review Report**

Clearly explain:

* Why automation stopped  
* Which rule failed  
* Which file requires attention  
* Recommended action

---

## **Design Principles**

* Human-friendly  
* Machine-readable  
* CI/CD compatible  
* Auditable  
* Plugin-aware

---

## **Output**

Produces:

### **Human Reports**

* Markdown  
* HTML  
* PDF (Future)

### **Machine Reports**

* JSON  
* SARIF

### **Repository Reports**

* Compliance Report  
* Migration Report  
* Validation Report  
* Repository Health Report  
* Manual Review Report  
* Rule Execution Report

# Component 14 — Coverage Dashboard

# **Updated Component 14 — Coverage Dashboard**

## **Purpose**

The Coverage Dashboard provides a real-time view of repository governance health.

Instead of manually reviewing reports, developers and engineering teams can instantly understand repository compliance, instrumentation coverage, rule execution, and governance trends.

It is intended for engineering managers, platform teams, repository owners, and DevOps teams.

---

## **Responsibilities**

### **Repository Coverage**

Display overall repository governance coverage.

Example

Repository Coverage

96%

---

### **Governance Module Coverage**

Display compliance for each governance module.

Example

Cost Instrumentation

98%

Logging

100%

Security

92%

Metrics

87%

---

### **Service Coverage**

Example

LLM

100%

STT

94%

TTS

86%

API

91%

---

### **Provider Coverage**

Example

OpenAI

100%

Claude

100%

Gemini

95%

Judge0

80%

---

### **Rule Coverage**

Track execution and success rate of every governance rule.

Example

COST\_001

PASS

LOG\_001

PASS

LOG\_002

FAIL

METRIC\_001

PASS

---

### **Repository Health Metrics**

Display

* Total Violations  
* Critical Issues  
* High Priority Issues  
* Pending Manual Reviews  
* Compliance Score

---

### **Historical Trends**

Track repository health over time.

Example

Week 1

82%

↓

Week 2

89%

↓

Week 3

96%

---

### **Multi-Repository Dashboard (Future)**

Display governance status across multiple repositories.

Example

Repository

Compliance

Owner

Last Scan

Pending Reviews

---

### **Real-Time Updates**

Dashboard refreshes automatically when:

* Repository Scan completes  
* Audit finishes  
* PR merged  
* Patch applied  
* Validation completed

---

## **Design Principles**

* Real-time  
* Plugin-aware  
* Historical  
* Multi-repository ready  
* Engineering-focused

---

## **Output**

Provides

* Repository Health  
* Coverage Metrics  
* Governance Trends  
* Rule Metrics  
* Provider Metrics  
* Executive Dashboard

---

# Component 15 — PR Review Bot

# **Updated Component 15 — PR Review Bot**

## **Purpose**

The PR Review Bot integrates the Repository Governance Framework directly into the software development lifecycle.

Instead of identifying violations after merge, it reviews Pull Requests before code is merged and provides immediate compliance feedback.

---

## **Responsibilities**

### **Analyze Pull Request**

Read

* Git Diff  
* Changed Files  
* Added Functions  
* Modified Functions

Only changed files are analyzed.

---

### **Incremental Analysis**

Reuse previous repository analysis.

Only newly modified code is processed.

This significantly reduces execution time.

---

### **Execute Governance Pipeline**

Run

* Compliance Engine  
* Gap Detection  
* Validation

only on changed code.

---

### **Generate Review Comments**

Example

Paid OpenAI call detected.

Missing:

✗ record\_event

✗ failure logger

✓ success logger

Suggested patch available.

---

### **Suggested Auto Fixes**

Instead of only reporting violations,

attach generated Git patches.

Developers can review and apply them directly.

---

### **Merge Policy Enforcement**

Repository policies determine merge behavior.

Example

Critical Violations

↓

Block Merge

Low Severity

↓

Warning Only

---

### **Manual Review Support**

If confidence falls below threshold,

the bot requests developer confirmation instead of auto-fixing.

---

### **Learning Feedback**

Accepted and rejected patches are sent back to the Pattern Learning Engine.

This improves future recommendations while never learning compliance violations.

---

### **CI/CD Integration**

Supports

* GitHub Actions  
* GitLab CI  
* Azure DevOps  
* Jenkins

Runs automatically on every Pull Request.

---

## **Design Principles**

* Incremental  
* Fast  
* Deterministic  
* Developer-friendly  
* CI/CD native

---

## **Output**

Produces

* PR Review Comments  
* Suggested Patches  
* Compliance Summary  
* Merge Recommendation  
* Manual Review Requests

---

# Cross-Cutting Component

# **Cross-Cutting Component — Idempotency & Conflict Manager**

## **Purpose**

The Idempotency & Conflict Manager is a framework-wide safety layer.

It ensures that repeated executions never generate duplicate modifications and that multiple governance plugins can safely modify the same source code.

Unlike other components, this module is used throughout the entire framework.

---

## **Responsibilities**

### **Idempotency Detection**

Detect if a repository is already compliant.

Example

record\_event already exists

↓

Skip modification

Prevent duplicate:

* record\_event  
* imports  
* loggers  
* timers  
* pricing entries

---

### **Conflict Detection**

Identify when multiple plugins modify the same location.

Example

Cost Plugin

↓

Logging Plugin

↓

Metrics Plugin

↓

Same Function

---

### **Conflict Resolution**

Merge compatible modifications into a single patch.

If conflicts cannot be resolved safely,

create a Manual Review task instead of generating invalid code.

---

### **Patch Composition**

Combine multiple rule outputs before Patch Generation.

Instead of sequential modifications,

generate one unified transformation.

---

### **Safe Re-Execution**

Support repeated execution.

Expected behavior

Run 1

↓

Repository Updated

↓

Run 2

↓

No Changes Required

---

### **Dry Run Mode**

Support preview mode.

Display:

* Planned modifications  
* Files affected  
* Rule execution  
* Patch summary

without modifying the repository.

---

### **Cross-Plugin Coordination**

Coordinate modifications across governance modules.

Example

Cost Rule

↓

Logging Rule

↓

Metrics Rule

↓

Single Unified Patch

---

## **Design Principles**

* Framework-wide  
* Deterministic  
* Idempotent  
* Conflict-aware  
* Safe-by-default  
* Dry-run capable

---

## **Output**

Produces

* Conflict Report  
* Idempotency Report  
* Unified Patch Plan  
* Dry Run Report  
* Manual Review Queue

# Data Models Design

# **Phase 1 — Data Models Design**

## **1\. Introduction**

* Purpose  
* Why Data Models exist  
* Design Principles  
* Architecture Overview

---

## **2\. Data Flow**

Show how data moves through the framework.

flowchart LR

Repository

\--\> RepositoryManifest

\--\> ASTIndex

\--\> DependencyInventory

\--\> CallGraph

\--\> RepositoryConvention

\--\> ComplianceResults

\--\> GapList

\--\> PatchPlan

\--\> ValidationReport

\--\> FinalReport

---

## **3\. Model Categories**

Separate models into logical groups.

### **Repository Models**

* RepositoryManifest  
* RepositoryMetadata  
* FileMetadata  
* DirectoryMetadata

---

### **AST Models**

* ASTIndex  
* ASTNode  
* Symbol  
* FunctionNode  
* ClassNode  
* ImportNode

---

### **Dependency Models**

* DependencyInventory  
* Provider  
* ProviderUsage  
* SDKInformation

---

### **Call Graph Models**

* CallGraph  
* CallNode  
* CallEdge  
* ExecutionPath  
* ContextFlow

---

### **Pattern Learning Models**

* RepositoryConvention  
* NamingDictionary  
* SemanticCache  
* ContextDictionary

---

### **Rule Engine Models**

* Rule  
* RuleDependency  
* RuleExecution  
* RuleContext

---

### **Compliance Models**

* Violation  
* ComplianceResult  
* ComplianceSummary

---

### **Planning Models**

* Gap  
* PatchPlan  
* PatchOperation  
* ManualReview

---

### **Validation Models**

* ValidationResult  
* ValidationSummary  
* MergeRecommendation

---

### **Reporting Models**

* RepositoryReport  
* CoverageReport  
* PRReview  
* DashboardMetrics

---

## **4\. Relationship Diagram**

Show how models relate.

classDiagram

RepositoryManifest \--\> ASTIndex

ASTIndex \--\> DependencyInventory

DependencyInventory \--\> CallGraph

CallGraph \--\> RepositoryConvention

RepositoryConvention \--\> ComplianceResult

ComplianceResult \--\> Gap

Gap \--\> PatchPlan

PatchPlan \--\> ValidationResult

ValidationResult \--\> RepositoryReport

---

## **5\. Model Design Standards**

Every model should define:

* Purpose  
* Owner Component  
* Producer  
* Consumer  
* Fields  
* Validation Rules  
* Serialization  
* Versioning

---

## **6\. Model Lifecycle**

flowchart LR

Created

\--\> Updated

\--\> Consumed

\--\> Archived

---

## **7\. Serialization**

Define:

* Pydantic Models  
* JSON Serialization  
* YAML Support  
* Cache Serialization

---

## **8\. Versioning**

Example

RepositoryManifest v1

↓

RepositoryManifest v2

Support backward compatibility.

---

## **9\. Validation Rules**

Every model should specify:

* Required fields  
* Optional fields  
* Defaults  
* Constraints  
* Enum values

---

## **10\. Error Models**

Standardize errors.

Examples

* RepositoryError  
* ParsingError  
* RuleError  
* ValidationError  
* PatchError

---

## **11\. Model Dependency Graph**

flowchart TD

RepositoryManifest

\--\> ASTIndex

ASTIndex

\--\> DependencyInventory

DependencyInventory

\--\> CallGraph

CallGraph

\--\> ComplianceResult

ComplianceResult

\--\> Gap

Gap

\--\> PatchPlan

PatchPlan

\--\> ValidationResult

ValidationResult

\--\> RepositoryReport

---

## **12\. Individual Model Specifications**

This is the largest section.

Each model gets its own subsection.

Example:

RepositoryManifest

Purpose

Producer

Consumer

Fields

Validation

Relationships

Example JSON

Example Python Model

Repeat for every model.

---

## **Recommended Order for Defining Models**

1. RepositoryManifest  
2. RepositoryMetadata  
3. FileMetadata  
4. ASTIndex  
5. ASTNode  
6. DependencyInventory  
7. Provider  
8. CallGraph  
9. RepositoryConvention  
10. Rule  
11. RuleDependency  
12. ComplianceResult  
13. Violation  
14. Gap  
15. PatchPlan  
16. PatchOperation  
17. ValidationResult  
18. RepositoryReport  
19. CoverageReport  
20. PRReview

---

# Phase 1 — Data Model Specification (Part 2\)

# **Phase 1 — Data Model Specification (Part 2\)**

This document defines the second set of core data models used throughout the Repository Governance Framework.

These models represent the parsed source code and become the foundation for dependency analysis, call graph generation, compliance evaluation, and patch generation.

---

# **6\. ASTNode**

## **Purpose**

`ASTNode` is the base model representing every parsed syntax node within the repository.

All specialized syntax models inherit from this model.

It provides common metadata shared across functions, classes, imports, variables, and statements.

---

## **Produced By**

* AST Analyzer

---

## **Consumed By**

* Dependency Analyzer  
* Call Graph Builder  
* Pattern Learning Engine  
* Compliance Engine  
* Patch Generator

---

## **Responsibilities**

* Represent a syntax node  
* Store source location  
* Store parent-child relationships  
* Provide navigation through the syntax tree

---

## **Fields**

| Field | Type | Required | Description |
| ----- | ----- | ----- | ----- |
| node\_id | UUID | ✅ | Unique node identifier |
| node\_type | enum | ✅ | Function, Class, Import, Variable, etc. |
| file\_path | string | ✅ | Source file |
| start\_line | integer | ✅ | Start line |
| end\_line | integer | ✅ | End line |
| start\_column | integer | ✅ | Column position |
| parent\_node | UUID | ❌ | Parent AST node |
| children | list\[UUID\] | ❌ | Child nodes |
| scope | string | ❌ | Local/Class/Global |

---

## **Relationships**

ASTIndex  
    │  
    ├── ASTNode  
    ├── FunctionNode  
    ├── ClassNode  
    └── ImportNode

---

# **7\. FunctionNode**

## **Purpose**

Represents every function or method discovered in the repository.

This is one of the most heavily used models in the framework.

---

## **Produced By**

* AST Analyzer

---

## **Consumed By**

* Call Graph Builder  
* Context Propagation Engine  
* Compliance Engine  
* Patch Generator

---

## **Responsibilities**

* Store function metadata  
* Store parameters  
* Track return values  
* Track function calls  
* Track decorators

---

## **Fields**

| Field | Type | Required | Description |
| ----- | ----- | ----- | ----- |
| function\_id | UUID | ✅ | Function ID |
| name | string | ✅ | Function name |
| file\_path | string | ✅ | File location |
| class\_name | string | ❌ | Parent class |
| parameters | list | ✅ | Function parameters |
| return\_type | string | ❌ | Return annotation |
| decorators | list | ❌ | Decorators |
| called\_functions | list | ❌ | Direct callees |
| caller\_functions | list | ❌ | Callers |
| contains\_paid\_call | boolean | ❌ | Paid provider usage |
| contains\_record\_event | boolean | ❌ | Instrumented |
| contains\_logger | boolean | ❌ | Logging present |

---

## **Relationships**

FunctionNode

↓

CallGraph

↓

Gap Detection

↓

Patch Planning

---

# **8\. ClassNode**

## **Purpose**

Represents every class defined within the repository.

Useful for repositories using service classes, managers, dependency injection, or OOP-heavy architectures.

---

## **Produced By**

* AST Analyzer

---

## **Consumed By**

* Dependency Analyzer  
* Call Graph Builder  
* Patch Generator

---

## **Responsibilities**

* Store class information  
* Store inheritance  
* Track methods  
* Track decorators

---

## **Fields**

| Field | Type | Required | Description |
| ----- | ----- | ----- | ----- |
| class\_id | UUID | ✅ | Class ID |
| class\_name | string | ✅ | Class name |
| file\_path | string | ✅ | Source file |
| parent\_classes | list | ❌ | Base classes |
| decorators | list | ❌ | Class decorators |
| methods | list\[FunctionNode\] | ✅ | Class methods |
| variables | list | ❌ | Class variables |

---

## **Relationships**

ClassNode

↓

FunctionNode

↓

CallGraph

---

# **9\. ImportNode**

## **Purpose**

Represents every import statement discovered in the repository.

The Dependency Analyzer uses this model to determine provider usage.

---

## **Produced By**

* AST Analyzer

---

## **Consumed By**

* Dependency Analyzer  
* Paid Service Detector

---

## **Responsibilities**

* Track imports  
* Track aliases  
* Identify providers  
* Build dependency inventory

---

## **Fields**

| Field | Type | Required | Description |
| ----- | ----- | ----- | ----- |
| import\_id | UUID | ✅ | Import ID |
| module | string | ✅ | Imported module |
| imported\_name | string | ❌ | Imported symbol |
| alias | string | ❌ | Import alias |
| file\_path | string | ✅ | Source file |
| line\_number | integer | ✅ | Import location |
| provider\_detected | boolean | ❌ | Paid provider |
| provider\_name | string | ❌ | Provider |

---

## **Relationships**

ImportNode

↓

Dependency Analyzer

↓

Provider Inventory

---

# **10\. Symbol**

## **Purpose**

Represents every discoverable symbol in the repository.

A symbol may represent:

* Variable  
* Constant  
* Function  
* Class  
* Parameter  
* Object instance

The Symbol table enables efficient repository-wide lookups.

---

## **Produced By**

* AST Analyzer

---

## **Consumed By**

* Call Graph Builder  
* Context Propagation Engine  
* Pattern Learning Engine

---

## **Responsibilities**

* Repository symbol lookup  
* Scope tracking  
* Reference tracking  
* Variable propagation

---

## **Fields**

| Field | Type | Required | Description |
| ----- | ----- | ----- | ----- |
| symbol\_id | UUID | ✅ | Symbol ID |
| name | string | ✅ | Symbol name |
| symbol\_type | enum | ✅ | Variable, Function, Class, Parameter |
| file\_path | string | ✅ | Source file |
| scope | string | ✅ | Local/Class/Global |
| defined\_line | integer | ✅ | Definition location |
| references | list | ❌ | Usage locations |
| inferred\_type | string | ❌ | Static type inference |

---

## **Relationships**

classDiagram

ASTIndex \--\> ASTNode

ASTNode \<|-- FunctionNode

ASTNode \<|-- ClassNode

ASTNode \<|-- ImportNode

ASTNode \<|-- Symbol

---

# **Data Flow**

flowchart LR

ASTIndex

\--\> ASTNode

ASTNode

\--\> FunctionNode

ASTNode

\--\> ClassNode

ASTNode

\--\> ImportNode

ASTNode

\--\> Symbol

FunctionNode

\--\> CallGraphBuilder

ImportNode

\--\> DependencyAnalyzer

Symbol

\--\> ContextPropagationEngine

---

## **Design Principles**

All syntax models should:

* Be immutable after creation.  
* Preserve source locations.  
* Maintain parent-child relationships.  
* Support fast repository-wide lookup.  
* Be reusable across every analysis component.  
* Remain independent of governance logic (no compliance or instrumentation fields beyond factual metadata).

# Phase 1 — Data Model Specification (Part 1\)

# **Phase 1 — Data Model Specification (Part 1\)**

These models form the foundation of the Repository Governance Framework. Every downstream component consumes one or more of these models, making them the source of truth for repository analysis.

---

# **1\. RepositoryManifest**

## **Purpose**

`RepositoryManifest` is the root object of the entire framework.

It represents the complete repository after the Repository Scanner finishes execution.

Every other component receives this object as its starting input.

---

## **Produced By**

* Repository Scanner

---

## **Consumed By**

* AST Analyzer  
* Dependency Analyzer  
* Call Graph Builder  
* Pattern Learning Engine  
* Compliance Engine

---

## **Responsibilities**

* Represent repository metadata  
* Store repository structure  
* Track discovered files  
* Store detected languages  
* Store detected frameworks  
* Store entry points  
* Store repository configuration

---

## **Fields**

| Field | Type | Required | Description |
| ----- | ----- | ----- | ----- |
| repository\_name | string | ✅ | Repository name |
| repository\_path | string | ✅ | Local repository path |
| repository\_type | enum | ✅ | Local / Git / GitHub / Zip |
| default\_branch | string | ✅ | Repository default branch |
| languages | list\[string\] | ✅ | Languages detected |
| frameworks | list\[string\] | ❌ | Frameworks detected |
| python\_version | string | ❌ | Python version |
| metadata | RepositoryMetadata | ✅ | Repository information |
| files | list\[FileMetadata\] | ✅ | Repository files |
| directories | list\[DirectoryMetadata\] | ✅ | Folder structure |
| entry\_points | list\[string\] | ❌ | Main application entry points |
| config\_files | list\[string\] | ❌ | Config files detected |
| ignored\_paths | list\[string\] | ❌ | Ignored folders/files |
| scan\_timestamp | datetime | ✅ | Scan completion time |

---

## **Validation Rules**

* Repository name cannot be empty  
* Repository path must exist  
* Languages cannot be empty  
* File list cannot be empty

---

## **Relationships**

RepositoryManifest  
      │  
      ├── RepositoryMetadata  
      ├── FileMetadata\[\]  
      └── DirectoryMetadata\[\]

---

# **2\. RepositoryMetadata**

## **Purpose**

Stores high-level information about the repository itself.

Unlike RepositoryManifest, this model contains only repository identity and statistics.

---

## **Produced By**

* Repository Scanner

---

## **Consumed By**

* Dashboard  
* Reports  
* Coverage Engine

---

## **Responsibilities**

* Repository identity  
* Repository statistics  
* Scan summary

---

## **Fields**

| Field | Type | Required | Description |
| ----- | ----- | ----- | ----- |
| repository\_id | UUID | ✅ | Internal identifier |
| repository\_name | string | ✅ | Repository name |
| owner | string | ❌ | Owner/Organization |
| git\_url | string | ❌ | Repository URL |
| current\_branch | string | ✅ | Active branch |
| latest\_commit | string | ❌ | Latest commit hash |
| total\_files | integer | ✅ | Number of files |
| source\_files | integer | ✅ | Supported source files |
| ignored\_files | integer | ❌ | Ignored files |
| scan\_duration | float | ❌ | Scan duration |
| created\_at | datetime | ✅ | Creation timestamp |

---

## **Validation Rules**

* Repository ID must be unique  
* File counts cannot be negative

---

## **Relationships**

RepositoryManifest

↓

RepositoryMetadata

---

# **3\. FileMetadata**

## **Purpose**

Represents every source file inside the repository.

Every file analyzed by the framework has exactly one FileMetadata object.

---

## **Produced By**

* Repository Scanner

---

## **Consumed By**

* AST Analyzer  
* Dependency Analyzer  
* Call Graph Builder  
* Validation Engine

---

## **Responsibilities**

* File identity  
* File location  
* File statistics  
* Incremental analysis support

---

## **Fields**

| Field | Type | Required | Description |
| ----- | ----- | ----- | ----- |
| file\_id | UUID | ✅ | Unique file identifier |
| file\_path | string | ✅ | Relative path |
| absolute\_path | string | ✅ | Absolute path |
| file\_name | string | ✅ | File name |
| extension | string | ✅ | File extension |
| language | string | ✅ | Detected language |
| size\_bytes | integer | ✅ | File size |
| content\_hash | string | ✅ | SHA256 hash |
| last\_modified | datetime | ✅ | Modification time |
| is\_entry\_point | boolean | ❌ | Entry point flag |
| ignored | boolean | ❌ | Ignore status |
| parser | string | ❌ | Parser selected |

---

## **Validation Rules**

* Path must exist  
* Hash required  
* Language required

---

## **Relationships**

RepositoryManifest

↓

FileMetadata

↓

ASTIndex

---

# **4\. DirectoryMetadata**

## **Purpose**

Represents repository folder hierarchy.

Used for repository understanding, business domain inference, and use-case detection.

---

## **Produced By**

* Repository Scanner

---

## **Consumed By**

* Pattern Learning Engine  
* Repository Reports

---

## **Responsibilities**

* Folder hierarchy  
* Module grouping  
* Business domain discovery

---

## **Fields**

| Field | Type | Required | Description |
| ----- | ----- | ----- | ----- |
| directory\_id | UUID | ✅ | Unique identifier |
| directory\_name | string | ✅ | Folder name |
| relative\_path | string | ✅ | Relative path |
| absolute\_path | string | ✅ | Absolute path |
| parent\_directory | string | ❌ | Parent folder |
| child\_directories | list\[string\] | ❌ | Children |
| python\_files | integer | ❌ | Python file count |
| total\_files | integer | ❌ | Total file count |

---

## **Validation Rules**

* Path must exist  
* Directory name required

---

## **Relationships**

RepositoryManifest

↓

DirectoryMetadata

↓

FileMetadata

---

# **5\. ASTIndex**

## **Purpose**

`ASTIndex` is the master index produced after repository parsing.

It provides fast access to every discovered symbol, function, class, import, and syntax node.

Instead of repeatedly parsing files, every downstream component queries the ASTIndex.

---

## **Produced By**

* AST Analyzer

---

## **Consumed By**

* Dependency Analyzer  
* Call Graph Builder  
* Pattern Learning Engine  
* Compliance Engine  
* Gap Detection Engine  
* Patch Generator  
* Validation Engine

---

## **Responsibilities**

* Repository syntax index  
* Symbol lookup  
* Function lookup  
* Class lookup  
* Import lookup  
* Position lookup  
* Scope lookup

---

## **Fields**

| Field | Type | Required | Description |
| ----- | ----- | ----- | ----- |
| repository\_id | UUID | ✅ | Repository reference |
| indexed\_files | integer | ✅ | Parsed files |
| parser | string | ✅ | Tree-sitter / LibCST |
| functions | list\[FunctionNode\] | ✅ | All functions |
| classes | list\[ClassNode\] | ✅ | All classes |
| imports | list\[ImportNode\] | ✅ | All imports |
| symbols | list\[Symbol\] | ✅ | Repository symbols |
| decorators | list | ❌ | Decorators |
| exceptions | list | ❌ | Exception blocks |
| generated\_at | datetime | ✅ | Build timestamp |

---

## **Validation Rules**

* Repository ID required  
* Parser required  
* Index must not be empty

---

## **Relationships**

classDiagram

RepositoryManifest \--\> ASTIndex

ASTIndex \--\> FunctionNode

ASTIndex \--\> ClassNode

ASTIndex \--\> ImportNode

ASTIndex \--\> Symbol

---

# **Data Flow**

flowchart LR

Repository

\--\> RepositoryManifest

\--\> RepositoryMetadata

\--\> FileMetadata

\--\> DirectoryMetadata

\--\> ASTIndex

ASTIndex

\--\> DependencyAnalyzer

---

## **Design Principles**

All data models in the framework must follow these principles:

* Immutable after creation wherever possible.  
* Strongly typed using Pydantic models.  
* JSON serializable.  
* Versionable for backward compatibility.  
* Independent of business logic.  
* Shared across all components through well-defined interfaces.

# Phase 1 — Data Model Specification (Part 4\)

# **Phase 1 — Data Model Specification (Part 4\)**

This document defines the remaining Repository Intelligence models.

These models capture execution flow, context propagation, and repository conventions. They are primarily consumed by the Pattern Learning Engine, Compliance Engine, Context Propagation Engine, and Instrumentation Planner.

---

# **16\. CallNode**

## **Purpose**

Represents an individual executable node within the repository call graph.

A CallNode typically corresponds to a function or method that participates in an execution path.

---

## **Produced By**

* Call Graph Builder

---

## **Consumed By**

* Context Propagation Engine  
* Instrumentation Planner  
* Validation Engine

---

## **Responsibilities**

* Represent executable functions  
* Store execution metadata  
* Track parent-child relationships

---

## **Fields**

| Field | Type | Required | Description |
| ----- | ----- | ----- | ----- |
| node\_id | UUID | ✅ | Node identifier |
| function\_name | string | ✅ | Function name |
| file\_path | string | ✅ | Source file |
| node\_type | enum | ✅ | Handler, Helper, Service, Provider |
| parent\_node | UUID | ❌ | Parent caller |
| child\_nodes | list\[UUID\] | ❌ | Called functions |
| depth | integer | ❌ | Call depth |
| contains\_provider\_call | boolean | ❌ | External provider call |
| execution\_order | integer | ❌ | Execution sequence |

---

# **17\. CallEdge**

## **Purpose**

Represents a relationship between two CallNodes.

---

## **Produced By**

* Call Graph Builder

---

## **Consumed By**

* Context Propagation Engine  
* Validation Engine

---

## **Responsibilities**

* Store caller-callee relationship  
* Track execution direction

---

## **Fields**

| Field | Type | Required | Description |
| ----- | ----- | ----- | ----- |
| edge\_id | UUID | ✅ | Edge identifier |
| source\_node | UUID | ✅ | Caller |
| target\_node | UUID | ✅ | Callee |
| edge\_type | enum | ✅ | Direct, Async, Callback |
| conditional | boolean | ❌ | Conditional execution |
| recursive | boolean | ❌ | Recursive call |

---

# **18\. ExecutionPath**

## **Purpose**

Represents one complete execution path from an entry point to a terminal provider call.

Example

API Handler

↓

Business Service

↓

Helper

↓

OpenAI

↓

record\_event

---

## **Produced By**

* Call Graph Builder

---

## **Consumed By**

* Compliance Engine  
* Instrumentation Planner  
* Context Propagation Engine

---

## **Responsibilities**

* Represent end-to-end execution flow  
* Identify instrumentation ownership  
* Track provider location

---

## **Fields**

| Field | Type | Required | Description |
| ----- | ----- | ----- | ----- |
| path\_id | UUID | ✅ | Path identifier |
| entry\_point | string | ✅ | Root handler |
| nodes | list\[CallNode\] | ✅ | Ordered execution path |
| provider | Provider | ❌ | Provider reached |
| depth | integer | ❌ | Call depth |
| execution\_type | enum | ❌ | Sync / Async |

---

# **19\. ContextFlow**

## **Purpose**

Represents how execution context flows across the repository.

This model is the foundation of the Context Propagation Engine.

---

## **Produced By**

* Call Graph Builder

---

## **Consumed By**

* Context Propagation Engine  
* Validation Engine

---

## **Responsibilities**

Track propagation of

* func\_name  
* token  
* user\_id  
* request\_id  
* session\_id  
* trace\_id

---

## **Fields**

| Field | Type | Required | Description |
| ----- | ----- | ----- | ----- |
| flow\_id | UUID | ✅ | Flow identifier |
| context\_variable | string | ✅ | Variable name |
| origin\_node | UUID | ✅ | Where it originates |
| propagated\_nodes | list\[UUID\] | ✅ | Traversed nodes |
| missing\_nodes | list\[UUID\] | ❌ | Missing propagation |
| propagation\_complete | boolean | ❌ | Status |

---

# **20\. RepositoryConvention**

## **Purpose**

Represents repository-specific conventions discovered by the Pattern Learning Engine.

Unlike Compliance Rules, these are observations—not requirements.

---

## **Produced By**

* Pattern Learning Engine

---

## **Consumed By**

* Instrumentation Planner  
* Patch Generator  
* PR Review Bot

---

## **Responsibilities**

Learn repository conventions such as

* feature naming  
* use cases  
* helper naming  
* logging style  
* context naming

---

## **Fields**

| Field | Type | Required | Description |
| ----- | ----- | ----- | ----- |
| convention\_id | UUID | ✅ | Convention identifier |
| naming\_dictionary | NamingDictionary | ✅ | Naming conventions |
| context\_dictionary | ContextDictionary | ✅ | Context variables |
| logging\_style | string | ❌ | Logging convention |
| helper\_patterns | list\[string\] | ❌ | Helper naming |
| business\_taxonomy | list\[string\] | ❌ | Repository domains |
| confidence | float | ❌ | Learning confidence |

---

## **Relationships**

classDiagram

CallGraph \--\> CallNode

CallGraph \--\> CallEdge

CallGraph \--\> ExecutionPath

ExecutionPath \--\> ContextFlow

ContextFlow \--\> RepositoryConvention

RepositoryConvention \--\> InstrumentationPlanner

---

# **Data Flow**

flowchart LR

CallGraph

\--\> CallNode

\--\> CallEdge

\--\> ExecutionPath

ExecutionPath

\--\> ContextFlow

ContextFlow

\--\> RepositoryConvention

RepositoryConvention

\--\> PatternLearningEngine

RepositoryConvention

\--\> InstrumentationPlanner

RepositoryConvention

\--\> PatchGenerator

---

## **Design Principles**

These models should:

* Represent repository execution, not compliance.  
* Be generated deterministically.  
* Support incremental updates.  
* Preserve execution ordering.  
* Be reusable across governance plugins.  
* Remain independent of business logic and rule execution.

# Phase 1 — Data Model Specification (Part 3\)

# **Phase 1 — Data Model Specification (Part 3\)**

This document defines the Dependency Analysis and Call Graph models.

These models are responsible for understanding external services, repository dependencies, and execution flow. They are heavily consumed by the Paid Service Detector, Compliance Engine, Context Propagation Engine, and Instrumentation Planner.

---

# **11\. DependencyInventory**

## **Purpose**

`DependencyInventory` is the master catalog of all external dependencies discovered within the repository.

It consolidates SDKs, third-party libraries, HTTP clients, provider wrappers, and external services into a single searchable model.

---

## **Produced By**

* Dependency Analyzer

---

## **Consumed By**

* Paid Service Detector  
* Compliance Engine  
* Report Generator  
* Coverage Dashboard

---

## **Responsibilities**

* Maintain repository dependency inventory  
* Track SDK versions  
* Track provider usage  
* Track dependency locations  
* Support provider discovery

---

## **Fields**

| Field | Type | Required | Description |
| ----- | ----- | ----- | ----- |
| repository\_id | UUID | ✅ | Repository reference |
| providers | list\[Provider\] | ✅ | All detected providers |
| sdk\_information | list\[SDKInformation\] | ✅ | SDK metadata |
| http\_clients | list\[string\] | ❌ | requests, httpx, aiohttp |
| environment\_variables | list\[string\] | ❌ | Provider API keys |
| generated\_at | datetime | ✅ | Scan timestamp |

---

## **Validation Rules**

* Repository ID required  
* Duplicate providers not allowed

---

## **Relationships**

DependencyInventory

↓

Provider

↓

ProviderUsage

↓

SDKInformation

---

# **12\. Provider**

## **Purpose**

Represents a unique external provider used by the repository.

A provider may expose one or more services such as LLM, STT, TTS, OCR, Vision, or REST APIs.

---

## **Produced By**

* Dependency Analyzer  
* Paid Service Detector

---

## **Consumed By**

* Compliance Engine  
* Coverage Dashboard  
* Pricing Engine  
* Report Generator

---

## **Responsibilities**

* Identify provider  
* Classify provider  
* Track provider capabilities

---

## **Fields**

| Field | Type | Required | Description |
| ----- | ----- | ----- | ----- |
| provider\_id | UUID | ✅ | Provider ID |
| provider\_name | string | ✅ | OpenAI, Claude, etc. |
| category | enum | ✅ | LLM, STT, API, etc. |
| sdk | string | ❌ | SDK name |
| version | string | ❌ | SDK version |
| pricing\_available | boolean | ❌ | Pricing configured |
| supported\_models | list\[string\] | ❌ | Supported models |
| detected\_files | list\[string\] | ❌ | Files using provider |

---

## **Validation Rules**

* Provider name required  
* Category required

---

## **Relationships**

Provider

↓

ProviderUsage

↓

Compliance

---

# **13\. ProviderUsage**

## **Purpose**

Represents every individual usage of an external provider.

Unlike the Provider model, which represents a service globally, ProviderUsage represents a specific invocation inside the repository.

---

## **Produced By**

* Paid Service Detector

---

## **Consumed By**

* Compliance Engine  
* Gap Detection Engine  
* Instrumentation Planner

---

## **Responsibilities**

* Track provider calls  
* Track service type  
* Track function ownership  
* Track instrumentation status

---

## **Fields**

| Field | Type | Required | Description |
| ----- | ----- | ----- | ----- |
| usage\_id | UUID | ✅ | Usage identifier |
| provider | Provider | ✅ | Provider reference |
| file\_path | string | ✅ | Source file |
| function\_name | string | ✅ | Function containing call |
| line\_number | integer | ✅ | Call location |
| service\_type | enum | ✅ | LLM, STT, TTS, API |
| sdk\_call | string | ❌ | SDK/API method |
| record\_event\_exists | boolean | ❌ | Existing instrumentation |
| logger\_exists | boolean | ❌ | Existing logging |

---

## **Validation Rules**

* Function required  
* Provider required  
* File required

---

## **Relationships**

Provider

↓

ProviderUsage

↓

Gap Detection

---

# **14\. SDKInformation**

## **Purpose**

Represents metadata about SDKs used within the repository.

Useful for detecting SDK-specific instrumentation patterns and version compatibility.

---

## **Produced By**

* Dependency Analyzer

---

## **Consumed By**

* Paid Service Detector  
* Patch Generator

---

## **Responsibilities**

* SDK version tracking  
* SDK capability detection  
* SDK compatibility

---

## **Fields**

| Field | Type | Required | Description |
| ----- | ----- | ----- | ----- |
| sdk\_name | string | ✅ | SDK name |
| version | string | ❌ | Installed version |
| package\_manager | string | ❌ | pip, poetry, etc. |
| import\_style | string | ❌ | Import pattern |
| supported\_services | list\[string\] | ❌ | LLM, Vision, etc. |
| detected\_files | list\[string\] | ❌ | Files importing SDK |

---

## **Validation Rules**

* SDK name required

---

## **Relationships**

SDKInformation

↓

Provider

↓

ProviderUsage

---

# **15\. CallGraph**

## **Purpose**

`CallGraph` represents the complete execution graph of the repository.

It identifies how execution flows between handlers, services, helpers, and provider calls.

The CallGraph is one of the most critical models in the framework because it enables context propagation and safe patch generation.

---

## **Produced By**

* Call Graph Builder

---

## **Consumed By**

* Context Propagation Engine  
* Compliance Engine  
* Instrumentation Planner  
* Patch Generator  
* Validation Engine

---

## **Responsibilities**

* Track caller-callee relationships  
* Track execution paths  
* Track helper chains  
* Track context flow  
* Identify handler ownership

---

## **Fields**

| Field | Type | Required | Description |
| ----- | ----- | ----- | ----- |
| graph\_id | UUID | ✅ | Graph identifier |
| nodes | list\[CallNode\] | ✅ | Function nodes |
| edges | list\[CallEdge\] | ✅ | Call relationships |
| entry\_points | list\[string\] | ✅ | Root handlers |
| execution\_paths | list\[ExecutionPath\] | ❌ | Complete execution chains |
| context\_flow | list\[ContextFlow\] | ❌ | Context propagation graph |
| generated\_at | datetime | ✅ | Build timestamp |

---

## **Validation Rules**

* Graph cannot be empty  
* Nodes required  
* Edges required

---

## **Relationships**

classDiagram

DependencyInventory \--\> Provider

Provider \--\> ProviderUsage

ProviderUsage \--\> CallGraph

CallGraph \--\> CallNode

CallGraph \--\> CallEdge

CallGraph \--\> ExecutionPath

CallGraph \--\> ContextFlow

---

# **Data Flow**

flowchart LR

ASTIndex

\--\> DependencyInventory

DependencyInventory

\--\> Provider

Provider

\--\> ProviderUsage

ProviderUsage

\--\> CallGraph

CallGraph

\--\> ComplianceEngine

CallGraph

\--\> ContextPropagationEngine

CallGraph

\--\> InstrumentationPlanner

---

## **Design Principles**

All dependency and call graph models should:

* Be immutable after creation.  
* Represent factual repository state only.  
* Remain independent of governance rules.  
* Preserve precise source locations.  
* Support incremental updates when only changed files are analyzed.  
* Be reusable across multiple governance plugins (Cost, Logging, Security, Metrics, etc.).

# Phase 1 — Data Model Specification (Part 5\)

# **Phase 1 — Data Model Specification (Part 5\)**

This document defines the final two core data models required by the Repository Governance Framework.

Unlike previous models, these are **cross-cutting runtime models** used throughout the framework. They are shared by multiple components and significantly reduce coupling between agents.

With these models, the Data Model phase is considered complete.

---

# **21\. ExecutionContext**

## **Purpose**

`ExecutionContext` is the central runtime object shared across the entire framework.

Instead of passing dozens of independent objects between components, every component receives a single `ExecutionContext` containing all required repository information, runtime configuration, caches, and execution state.

It acts as the shared working memory of the governance pipeline.

---

## **Produced By**

* Framework Orchestrator

---

## **Consumed By**

* Every Component

---

## **Responsibilities**

* Store current repository state  
* Share parsed repository models  
* Store runtime configuration  
* Store loaded plugins  
* Store loaded rules  
* Store caches  
* Maintain execution state

---

## **Fields**

| Field | Type | Required | Description |
| ----- | ----- | ----- | ----- |
| execution\_id | UUID | ✅ | Unique execution identifier |
| repository\_manifest | RepositoryManifest | ✅ | Repository information |
| ast\_index | ASTIndex | ✅ | Parsed repository |
| dependency\_inventory | DependencyInventory | ✅ | Dependencies |
| call\_graph | CallGraph | ✅ | Repository execution graph |
| repository\_convention | RepositoryConvention | ❌ | Learned conventions |
| active\_plugins | list | ❌ | Loaded governance plugins |
| loaded\_rules | list | ❌ | Active governance rules |
| semantic\_cache | SemanticCache | ❌ | Cached semantic decisions |
| runtime\_configuration | dict | ❌ | Framework configuration |
| execution\_mode | enum | ✅ | Bootstrap / Incremental / Audit / PR |
| dry\_run | boolean | ❌ | Preview mode |
| created\_at | datetime | ✅ | Execution timestamp |

---

## **Validation Rules**

* RepositoryManifest required  
* ASTIndex required  
* DependencyInventory required  
* CallGraph required

---

## **Relationships**

classDiagram

ExecutionContext \--\> RepositoryManifest

ExecutionContext \--\> ASTIndex

ExecutionContext \--\> DependencyInventory

ExecutionContext \--\> CallGraph

ExecutionContext \--\> RepositoryConvention

ExecutionContext \--\> SemanticCache

---

## **Design Principles**

* Shared across all components  
* Immutable wherever possible  
* Single source of runtime state  
* Minimize component coupling

---

# **22\. SemanticCache**

## **Purpose**

`SemanticCache` stores business-semantic decisions previously inferred by the LLM.

The objective is to eliminate unnecessary LLM calls by reusing existing decisions whenever the surrounding code has not changed.

This model is critical for reducing operational cost and improving execution speed.

---

## **Produced By**

* Pattern Learning Engine  
* LLM Classification Layer

---

## **Consumed By**

* Instrumentation Planner  
* Compliance Engine  
* PR Review Bot

---

## **Responsibilities**

* Cache semantic classifications  
* Prevent repeated LLM requests  
* Track confidence scores  
* Detect stale entries  
* Support incremental analysis

---

## **Cached Information**

Examples include:

* feature\_name  
* use\_case  
* provider classification  
* service\_type  
* business taxonomy

---

## **Fields**

| Field | Type | Required | Description |
| ----- | ----- | ----- | ----- |
| cache\_id | UUID | ✅ | Cache identifier |
| repository\_id | UUID | ✅ | Repository reference |
| file\_path | string | ✅ | Source file |
| function\_name | string | ✅ | Function name |
| content\_hash | string | ✅ | Function hash |
| feature\_name | string | ❌ | Cached feature |
| use\_case | string | ❌ | Cached use case |
| provider | string | ❌ | Cached provider |
| service\_type | string | ❌ | Cached service type |
| confidence | float | ❌ | LLM confidence |
| llm\_provider | string | ❌ | Claude, GPT, etc. |
| cache\_version | integer | ✅ | Schema version |
| last\_updated | datetime | ✅ | Last refresh |

---

## **Cache Validation**

Before using an entry verify:

* Repository unchanged  
* File hash unchanged  
* Function hash unchanged  
* Cache version compatible

If any validation fails,

the entry is discarded and regenerated.

---

## **Cache Lifecycle**

flowchart LR

LLM

\--\>

SemanticCache

\--\>

Reuse

\--\>

Repository Changed?

\--\>

|No|

Reuse Cache

Repository Changed?

\--\>

|Yes|

Regenerate Entry

---

## **Design Principles**

* Repository-specific  
* Versioned  
* Hash-based invalidation  
* LLM-agnostic  
* Incremental update support

---

## **Relationships**

classDiagram

SemanticCache \--\> RepositoryConvention

SemanticCache \--\> PatternLearningEngine

SemanticCache \--\> InstrumentationPlanner

SemanticCache \--\> PRReviewBot

---

# **Final Data Model Architecture**

flowchart TD

RepositoryManifest

\--\> ASTIndex

ASTIndex

\--\> DependencyInventory

DependencyInventory

\--\> CallGraph

CallGraph

\--\> RepositoryConvention

RepositoryConvention

\--\> Compliance

Compliance

\--\> Gap

Gap

\--\> PatchPlan

PatchPlan

\--\> Validation

Validation

\--\> Report

ExecutionContext

\--\> All Components

SemanticCache

\--\> PatternLearningEngine

SemanticCache

\--\> InstrumentationPlanner

SemanticCache

\--\> PRReviewBot

---

# Phase 2 — Rule Schema Design (Part 1\)

# **Phase 2 — Rule Schema Design (Part 1\)**

# **Rule Architecture**

The Rule Engine is the core of the Repository Governance Framework.

Instead of hardcoding repository checks into Python code, every governance decision is represented as a **Rule**.

This makes the framework:

* Plugin-based  
* Extensible  
* Configuration-driven  
* Easy to maintain  
* Easy to test  
* Easy to extend with future governance modules

---

# **Purpose**

The Rule Engine determines whether a repository complies with governance standards.

It does **not** modify source code.

Its only responsibility is to:

* Evaluate rules  
* Produce violations  
* Generate execution context  
* Pass actionable gaps to the Gap Detection Engine

---

# **Design Principles**

The Rule Engine should be:

* Configuration-driven  
* Deterministic  
* Plugin-aware  
* Dependency-aware  
* Extensible  
* Versioned  
* Independent of business logic

No rule should be hardcoded inside the Compliance Engine.

---

# **Rule Lifecycle**

Every rule follows the same lifecycle.

flowchart LR

RuleLoaded

\--\>

DependencyValidated

\--\>

ContextPrepared

\--\>

ConditionEvaluated

\--\>

RuleExecuted

\--\>

ResultGenerated

\--\>

ComplianceRecorded

---

# **Rule Categories**

Rules belong to governance modules.

Example

Cost Rules

Logging Rules

Security Rules

Metrics Rules

Observability Rules

Audit Rules

Documentation Rules

Each plugin contributes its own rules.

---

# **Rule Model**

Every rule should contain:

* Identity  
* Metadata  
* Dependencies  
* Conditions  
* Validation  
* Actions  
* Context  
* Severity  
* Priority

Every rule follows the same internal structure regardless of plugin.

---

# **Rule Metadata**

Each rule should define:

| Field | Description |
| ----- | ----- |
| Rule ID | Unique identifier |
| Name | Human-readable name |
| Plugin | Owning governance module |
| Description | Rule description |
| Version | Rule version |
| Author | Optional |
| Enabled | Active/Inactive |

---

# **Rule Priority**

Priority controls execution preference among independent rules.

Example

CRITICAL

HIGH

MEDIUM

LOW

Priority determines scheduling only.

It does **not** determine compliance severity.

---

# **Rule Severity**

Severity represents the impact of violating the rule.

Example

CRITICAL

HIGH

MEDIUM

LOW

INFO

Example

Missing

record\_event

↓

HIGH

Missing logger formatting

↓

LOW

---

# **Rule States**

Every rule moves through predefined states.

stateDiagram-v2

\[\*\] \--\> Loaded

Loaded \--\> Waiting

Waiting \--\> Executing

Executing \--\> Passed

Executing \--\> Failed

Executing \--\> Skipped

Passed \--\> Completed

Failed \--\> Completed

Skipped \--\> Completed

---

# **Rule Dependencies**

Rules are not executed independently.

They are connected through dependencies.

Example

Paid Call

↓

Cost Rule

↓

Logging Rule

↓

Metrics Rule

Logging should never execute unless Cost instrumentation exists.

---

# **Dependency Types**

## **Hard Dependency**

The child rule cannot execute until the parent succeeds.

Example

COST\_001

↓

LOG\_001

If COST\_001 fails,

LOG\_001 is skipped.

---

## **Soft Dependency**

The child prefers parent context,

but can execute independently.

Example

Security Rule

↓

Documentation Rule

Documentation may still execute even if Security fails.

---

# **Dependency Graph (DAG)**

The Rule Engine builds a Directed Acyclic Graph (DAG) before execution.

flowchart TD

COST\_001

\--\>

LOG\_001

\--\>

METRIC\_001

COST\_001

\--\>

AUDIT\_001

AUDIT\_001

\--\>

REPORT\_001

Rules may have multiple children.

Circular dependencies are not allowed.

---

# **Rule Context**

Rules should never rediscover information.

Instead,

they inherit execution context.

Example

Paid Provider

↓

Cost Rule

↓

Provider

Feature

Location

↓

Logging Rule

↓

Reuse Same Context

This reduces duplicate analysis.

---

# **Context Inheritance**

Every executed rule produces context.

Example

Provider

↓

OpenAI

Feature

↓

Question Generation

Location

↓

question\_generator.py:142

Child rules automatically receive this information.

---

# **Rule Inputs**

Each rule receives:

* ExecutionContext  
* Repository Models  
* Dependency Inventory  
* Call Graph  
* Repository Convention  
* Parent Rule Context

Rules should never access repository files directly.

---

# **Rule Outputs**

Each rule produces:

* Pass / Fail  
* Violations  
* Execution Context  
* Confidence Score  
* Suggested Actions

These outputs become inputs for downstream rules.

---

# **Rule Actions**

Rules never modify repositories directly.

Instead they produce actions.

Examples

Insert record\_event

Update Helper Signature

Add Logger

Add Pricing

Skip

Manual Review

These actions are consumed later by the Instrumentation Planner.

---

# **Rule Execution Order**

Execution follows dependency order,

not file order.

flowchart LR

Load Rules

\--\>

Build DAG

\--\>

Validate DAG

\--\>

Topological Sort

\--\>

Execute Rules

\--\>

Collect Results

---

# **Rule Validation**

Before execution every rule is validated.

Checks include:

* Missing metadata  
* Invalid dependency  
* Circular dependency  
* Duplicate Rule ID  
* Invalid severity  
* Invalid priority  
* Missing plugin

Invalid rules never execute.

---

# **Rule Versioning**

Rules should support versioning.

Example

COST\_001 v1

↓

COST\_001 v2

Allows backward compatibility across repositories.

---

# **Rule Ownership**

Every rule belongs to exactly one plugin.

Example

Cost Plugin

↓

COST\_001

COST\_002

COST\_003

Logging Plugin

↓

LOG\_001

LOG\_002

The framework never owns rules directly.

Plugins own rules.

---

# **Rule Architecture**

flowchart TD

Plugin

\--\>

Rule

\--\>

Dependency Graph

\--\>

Compliance Engine

\--\>

Rule Result

\--\>

Gap Detection

\--\>

Instrumentation Planner

---

# **Rule Execution Example**

Paid Provider Detected

↓

Execute COST\_001

↓

PASS

↓

Context Generated

↓

Execute LOG\_001

↓

PASS

↓

Execute METRIC\_001

↓

PASS

↓

Compliance Complete

---

# **Rule Design Principles**

Every rule in the Repository Governance Framework must:

* Be configuration-driven.  
* Be plugin-owned.  
* Be deterministic.  
* Be dependency-aware.  
* Support context inheritance.  
* Never modify source code directly.  
* Produce structured outputs.  
* Support versioning.  
* Be independently testable.  
* Be reusable across repositories.

---

# **Output of the Rule Engine**

After execution, the Rule Engine produces:

* Rule Execution Graph  
* Rule Results  
* Compliance Results  
* Violation List  
* Context Map  
* Suggested Actions  
* Execution Metrics

These outputs become the direct input for the Gap Detection Engine, which converts compliance violations into actionable repository modifications.

# Phase 2 — Rule Schema Design (Part 2\)

# **Phase 2 — Rule Schema Design (Part 2\)**

# **Rule Definition Schema (YAML)**

This document defines how governance rules are written.

The objective is to make every governance module configuration-driven instead of hardcoded.

Every plugin contributes its own YAML rule files, which are loaded dynamically by the Compliance Engine.

---

# **Rule Storage**

Each governance module owns its own rule definitions.

Example

rules/

├── cost/  
│   ├── cost\_rules.yaml  
│   └── pricing.yaml  
│  
├── logging/  
│   └── logging\_rules.yaml  
│  
├── security/  
│   └── security\_rules.yaml  
│  
├── metrics/  
│   └── metrics\_rules.yaml  
│  
└── observability/  
    └── tracing\_rules.yaml

The framework never hardcodes rules.

---

# **Rule Schema**

Every rule follows the same schema.

rule\_id:

plugin:

name:

description:

version:

enabled:

priority:

severity:

depends\_on:

dependency\_type:

condition:

require:

action:

context:

validation:

metadata:

---

# **Rule Fields**

## **Rule ID**

Unique identifier.

Example

COST\_001

LOG\_002

SEC\_004

---

## **Plugin**

Defines ownership.

Example

Cost

Logging

Security

Metrics

---

## **Name**

Human-readable rule name.

Example

Missing Record Event

---

## **Description**

Short explanation.

Example

Every paid provider call must generate a record\_event.

---

## **Version**

Rule version.

Example

1.0.0

---

## **Enabled**

Allows rules to be disabled without deleting them.

enabled: true

---

## **Priority**

Execution priority.

CRITICAL

HIGH

MEDIUM

LOW

---

## **Severity**

Impact if violated.

CRITICAL

HIGH

MEDIUM

LOW

INFO

---

# **Dependencies**

Rules may depend on other rules.

Example

depends\_on:

\- COST\_001

---

# **Dependency Type**

Supported values

HARD

SOFT

Hard

Parent must pass.

Soft

Parent context reused if available.

---

# **Conditions**

Conditions determine whether a rule should execute.

Example

condition:

paid\_provider\_detected: true

service\_type:

\- LLM

\- STT

Another example

condition:

record\_event\_exists: true

---

# **Requirements**

Defines what must exist.

Example

require:

record\_event: true

latency: true

feature\_name: true

---

# **Actions**

Rules never modify code directly.

Instead they emit actions.

Example

action:

type:

INSERT\_RECORD\_EVENT

planner:

instrumentation

Supported actions

INSERT\_RECORD\_EVENT

UPDATE\_SIGNATURE

ADD\_LOGGER

ADD\_TIMER

ADD\_PRICING

MANUAL\_REVIEW

SKIP

---

# **Context**

Defines which context should be inherited.

Example

context:

inherit:

\- provider

\- feature\_name

\- use\_case

\- function\_location

---

# **Validation**

Rule-level validation.

Example

validation:

require\_provider: true

require\_ast: true

require\_call\_graph: true

---

# **Metadata**

Plugin-specific metadata.

Example

metadata:

owner:

Cost Team

documentation:

internal wiki

---

# **Complete Example**

## **Cost Rule**

rule\_id: COST\_001

plugin: Cost

name: Missing Record Event

description: Every paid provider call must generate a record\_event.

version: 1.0.0

enabled: true

priority: HIGH

severity: HIGH

condition:

  paid\_provider\_detected: true

require:

  record\_event: true

action:

  type: INSERT\_RECORD\_EVENT

context:

  inherit:

    \- provider

    \- feature\_name

    \- use\_case

---

## **Logging Rule**

rule\_id: LOG\_001

plugin: Logging

name: Success Logger

depends\_on:

  \- COST\_001

dependency\_type: HARD

condition:

  record\_event\_exists: true

require:

  success\_logger: true

action:

  type: ADD\_LOGGER

context:

  inherit:

    \- provider

    \- feature\_name

---

## **Metrics Rule**

rule\_id: METRIC\_001

plugin: Metrics

depends\_on:

  \- LOG\_001

dependency\_type: HARD

condition:

  success\_logger\_exists: true

require:

  metrics: true

action:

  type: ADD\_METRICS

---

# **Rule Validation**

Every rule is validated before loading.

Checks include

* Duplicate Rule ID  
* Missing Plugin  
* Invalid Dependency  
* Circular Dependency  
* Missing Action  
* Invalid Severity  
* Invalid Priority  
* Missing Required Fields

Invalid rules are rejected.

---

# **Rule Inheritance**

Rules inherit execution context.

flowchart TD

COST\_001

\--\>

LOG\_001

\--\>

METRIC\_001

Example

Provider

↓

OpenAI

↓

Feature

↓

Question Generation

↓

Logging Rule

↓

Reuse Context

No repeated analysis.

---

# **Plugin Rule Registration**

During startup

Framework

↓

Discover Plugins

↓

Load YAML

↓

Validate Rules

↓

Register Rules

↓

Build DAG

↓

Ready

---

# **Rule Folder Architecture**

rules/

├── cost/  
│   ├── cost\_rules.yaml  
│   └── pricing.yaml  
│  
├── logging/  
│   └── logging\_rules.yaml  
│  
├── security/  
│   └── security\_rules.yaml  
│  
├── metrics/  
│   └── metrics\_rules.yaml  
│  
└── observability/  
    └── tracing\_rules.yaml

---

# **Design Principles**

Every rule should:

* Be YAML-based  
* Be plugin-owned  
* Support versioning  
* Support dependencies  
* Support context inheritance  
* Produce actions only  
* Never modify code  
* Be independently testable  
* Be reusable across repositories

---

# **Output**

After loading all YAML files, the framework produces:

* Validated Rule Registry  
* Dependency Graph  
* Plugin Registry  
* Execution Plan  
* Rule Metadata Index

These outputs become the input to the Rule Execution Engine, which evaluates rules against the repository and generates compliance results.

# Phase 2 — Rule Schema Design (Part 3\)

# **Phase 2 — Rule Schema Design (Part 3\)**

# **Rule Execution Engine**

The Rule Execution Engine is responsible for executing governance rules against the repository.

Unlike the Rule Schema, which defines **what** a rule is, the Rule Execution Engine defines **how** rules are loaded, scheduled, executed, and evaluated.

It is the runtime core of the Compliance Engine.

---

# **Purpose**

The Rule Execution Engine should:

* Load governance rules  
* Validate rule definitions  
* Build the dependency graph  
* Execute rules in the correct order  
* Share execution context  
* Generate compliance results  
* Produce structured outputs

The Rule Execution Engine never modifies source code.

Its only responsibility is rule evaluation.

---

# **High-Level Architecture**

flowchart TD

Start

\--\>

Load Plugins

\--\>

Load YAML Rules

\--\>

Validate Rules

\--\>

Build Dependency DAG

\--\>

Topological Sort

\--\>

Create Execution Plan

\--\>

Execute Rules

\--\>

Collect Results

\--\>

Compliance Report

\--\>

Gap Detection

---

# **Rule Loading**

During startup the engine discovers every governance plugin.

Example

Cost Plugin

Logging Plugin

Security Plugin

Metrics Plugin

Observability Plugin

Each plugin registers its rules.

---

# **Rule Registry**

After loading, every rule is stored in a centralized registry.

Example

Rule Registry

├── COST\_001

├── COST\_002

├── LOG\_001

├── LOG\_002

├── METRIC\_001

└── SEC\_001

The registry becomes the source of truth for execution.

---

# **Rule Validation**

Before execution every rule is validated.

Checks include:

* Duplicate Rule IDs  
* Missing Plugin  
* Missing Action  
* Invalid Severity  
* Invalid Priority  
* Missing Required Fields  
* Invalid YAML  
* Invalid Dependencies  
* Circular Dependencies

Invalid rules are rejected before execution begins.

---

# **Dependency Graph Construction**

The engine converts all loaded rules into a Directed Acyclic Graph (DAG).

Example

flowchart TD

COST\_001

\--\>

LOG\_001

\--\>

METRIC\_001

COST\_001

\--\>

AUDIT\_001

AUDIT\_001

\--\>

REPORT\_001

Only valid DAGs are accepted.

---

# **Topological Sorting**

After the DAG is built, rules are sorted into execution order.

Example

1

↓

COST\_001

2

↓

LOG\_001

3

↓

METRIC\_001

Rules are never executed before their dependencies.

---

# **Execution Context**

Before each rule executes,

the engine prepares an ExecutionContext.

This contains:

* RepositoryManifest  
* ASTIndex  
* DependencyInventory  
* CallGraph  
* RepositoryConvention  
* SemanticCache  
* Parent Rule Context  
* Runtime Configuration

Every rule receives the same standardized context object.

---

# **Context Sharing**

Parent rules produce execution context.

Child rules automatically inherit it.

Example

COST\_001

↓

Provider \= OpenAI

↓

Feature \= Question Generation

↓

LOG\_001

↓

Reuse Provider

Reuse Feature

Reuse File Location

No repeated repository analysis.

---

# **Rule Evaluation**

Every rule follows the same execution pipeline.

flowchart LR

Rule

\--\>

Check Dependencies

\--\>

Prepare Context

\--\>

Evaluate Conditions

\--\>

Execute Rule

\--\>

Generate Result

\--\>

Publish Context

---

# **Rule Results**

Every executed rule produces:

* Status  
* Violations  
* Confidence  
* Execution Time  
* Context  
* Suggested Actions

Example

Rule

↓

PASS

↓

Violation Count \= 0

↓

Execution Time \= 18ms

---

# **Rule States**

Possible execution states

Loaded

Waiting

Executing

Passed

Failed

Skipped

Completed

Rules remain immutable after completion.

---

# **Parallel Execution**

Independent rules may execute in parallel.

Example

flowchart TD

COST\_001

\--\>

LOG\_001

SEC\_001

\--\>

AUDIT\_001

Security rules may execute independently while logging waits for cost instrumentation.

This improves performance for large repositories.

---

# **Failure Handling**

If a rule fails

Example

Dependency Missing

↓

Rule Skipped

↓

Reason Recorded

↓

Continue Execution

The framework should fail gracefully.

One failed rule should never terminate the entire pipeline.

---

# **Retry Strategy**

Transient failures may be retried.

Applicable only for:

* LLM failures  
* Cache failures  
* Temporary plugin failures

Static analysis failures are never retried.

---

# **Rule Metrics**

Collect runtime metrics for every execution.

Example

Execution Time

Memory Usage

Rules Executed

Rules Passed

Rules Failed

Rules Skipped

Average Rule Time

Useful for optimization.

---

# **Rule Caching**

Avoid executing unchanged rules.

If:

* Repository unchanged  
* Rule unchanged  
* Context unchanged

Reuse previous result.

This significantly improves Incremental Mode.

---

# **Rule Conflict Detection**

Two rules may request incompatible actions.

Example

Cost Plugin

↓

Modify Function

Logging Plugin

↓

Modify Same Function

Instead of resolving here,

the conflict is forwarded to the Idempotency & Conflict Manager.

---

# **Execution Report**

After execution,

the engine produces:

* Rule Execution Order  
* Execution Graph  
* Rule Results  
* Violations  
* Execution Metrics  
* Context Map  
* Suggested Actions

---

# **Complete Execution Flow**

flowchart TD

Load Plugins

\--\>

Register Rules

\--\>

Validate Rules

\--\>

Build DAG

\--\>

Topological Sort

\--\>

Prepare Execution Context

\--\>

Execute Rules

\--\>

Generate Results

\--\>

Compliance Report

\--\>

Gap Detection Engine

\--\>

Instrumentation Planner

---

# **Design Principles**

The Rule Execution Engine must be:

* Deterministic  
* Dependency-aware  
* Plugin-driven  
* Context-aware  
* Incremental  
* Parallelizable  
* Cache-aware  
* Fail-safe  
* Extensible  
* Independent of source-code modification

---

# **Final Output**

The Rule Execution Engine produces the following artifacts:

* Rule Registry  
* Rule Execution Graph  
* Dependency DAG  
* Rule Results  
* Compliance Results  
* Execution Metrics  
* Context Map  
* Suggested Actions  
* Violation List

These outputs are passed directly to the **Gap Detection Engine**, which converts rule violations into actionable implementation plans for the Instrumentation Planner.

# Phase 3 — Plugin Interface Design (Plugin SDK)

# **Phase 3 — Plugin Interface Design (Plugin SDK)**

# **Overview**

The Repository Governance Framework is designed to be **plugin-driven**.

The core framework should never contain governance-specific logic.

Instead, every governance domain (Cost, Logging, Security, Metrics, Observability, etc.) is implemented as an independent plugin.

This allows new governance modules to be added without modifying the framework itself.

---

# **Purpose**

The Plugin SDK defines:

* How plugins are discovered  
* How plugins register themselves  
* How plugins contribute rules  
* How plugins participate in repository analysis  
* How plugins generate patches  
* How plugins validate changes

The framework interacts only with the Plugin Interface, never with plugin implementations directly.

---

# **Plugin Lifecycle**

Every plugin follows the same lifecycle.

flowchart LR

Plugin Loaded

\--\>

Plugin Registered

\--\>

Rules Loaded

\--\>

Analysis

\--\>

Planning

\--\>

Patch Generation

\--\>

Validation

\--\>

Reporting

\--\>

Plugin Complete

---

# **Plugin Architecture**

flowchart TD

Repository Governance Framework

\--\>

Plugin Manager

Plugin Manager

\--\>

Cost Plugin

Plugin Manager

\--\>

Logging Plugin

Plugin Manager

\--\>

Security Plugin

Plugin Manager

\--\>

Metrics Plugin

Plugin Manager

\--\>

Future Plugins

---

# **Plugin Responsibilities**

Every plugin should be responsible for:

* Registering itself  
* Providing governance rules  
* Analyzing repository data  
* Producing compliance results  
* Generating patch recommendations  
* Validating generated patches  
* Producing plugin-specific reports

---

# **Plugin Interface**

Every plugin must implement a common interface.

Required methods:

initialize()

register\_rules()

analyze()

plan()

validate()

report()

shutdown()

---

# **Plugin Initialization**

Executed once during framework startup.

Responsibilities

* Load configuration  
* Validate plugin  
* Register capabilities  
* Load rule files

---

# **Rule Registration**

Every plugin contributes its own rules.

Example

Cost Plugin

↓

COST\_001

COST\_002

COST\_003

Logging Plugin

↓

LOG\_001

LOG\_002

The Plugin Manager automatically registers these rules with the Compliance Engine.

---

# **Analysis Phase**

The framework provides the plugin with:

* ExecutionContext  
* RepositoryManifest  
* ASTIndex  
* DependencyInventory  
* CallGraph  
* RepositoryConvention

The plugin performs only plugin-specific analysis.

Example

Cost Plugin

↓

Find paid provider calls

Logging Plugin

↓

Find missing success/failure loggers

---

# **Planning Phase**

Plugins never modify code.

Instead they generate patch recommendations.

Example

Insert record\_event

Add logger

Update helper signature

Manual Review

These recommendations are merged by the Instrumentation Planner.

---

# **Validation Phase**

Each plugin validates only its own governance rules.

Example

Cost Plugin validates:

* record\_event  
* pricing  
* latency

Logging Plugin validates:

* success logger  
* failure logger

Security Plugin validates:

* secrets  
* credentials

---

# **Reporting Phase**

Plugins generate plugin-specific reports.

Example

Cost Report

↓

Instrumentation Coverage

↓

Provider Usage

↓

Pricing Status

---

# **Plugin Folder Structure**

plugins/

├── cost/  
│   ├── plugin.py  
│   ├── rules/  
│   ├── planner.py  
│   ├── validator.py  
│   ├── report.py  
│   └── config.yaml  
│  
├── logging/  
│  
├── security/  
│  
├── metrics/  
│  
└── observability/

---

# **Plugin Registration**

Framework startup

flowchart TD

Framework Start

\--\>

Discover Plugins

\--\>

Load Plugin

\--\>

Validate Plugin

\--\>

Register Plugin

\--\>

Load Rules

\--\>

Ready

Plugins should be discovered dynamically using Python entry points or a plugin registry.

---

# **Plugin Communication**

Plugins should never communicate directly.

All communication happens through:

* ExecutionContext  
* Rule Engine  
* Plugin Manager

Example

flowchart LR

Cost Plugin

\--\>

Plugin Manager

\--\>

Logging Plugin

This keeps plugins loosely coupled.

---

# **Plugin Dependencies**

Plugins may depend on other plugins.

Example

Cost Plugin

↓

Logging Plugin

↓

Metrics Plugin

The Plugin Manager validates dependency order before execution.

---

# **Plugin Configuration**

Each plugin owns its own configuration.

Example

plugins/

cost/

config.yaml

plugins/

logging/

config.yaml

The framework never hardcodes plugin settings.

---

# **Plugin Versioning**

Every plugin should define:

* Name  
* Version  
* Supported Framework Version  
* Author  
* Description

This allows backward compatibility as the framework evolves.

---

# **Plugin Isolation**

Plugins should execute independently.

If one plugin fails,

the remaining plugins continue execution.

Example

Security Plugin

↓

Failure

↓

Cost Plugin

↓

Continue Execution

---

# **Plugin Capabilities**

Each plugin declares what it supports.

Example

Cost Plugin

✓ Analysis

✓ Planning

✓ Validation

✓ Reporting

Future plugins may support only analysis or reporting.

---

# **Plugin Output**

Each plugin produces:

* Compliance Results  
* Violations  
* Suggested Actions  
* Validation Results  
* Reports

The framework merges outputs from all plugins before continuing.

---

# **Plugin SDK Architecture**

flowchart TD

Plugin

\--\>

Analyzer

\--\>

Rules

\--\>

Planner

\--\>

Validator

\--\>

Reporter

Every plugin follows the same internal structure.

---

# **Example Cost Plugin**

Cost Plugin

├── Analyzer

├── Rule Files

├── Planner

├── Validator

├── Reporter

└── Configuration

---

# **Example Logging Plugin**

Logging Plugin

├── Analyzer

├── Rule Files

├── Planner

├── Validator

└── Reporter

---

# **Plugin Manager Responsibilities**

The Plugin Manager should:

* Discover plugins  
* Load plugins  
* Validate plugins  
* Register rules  
* Resolve plugin dependencies  
* Initialize plugins  
* Shutdown plugins  
* Collect plugin outputs

The Plugin Manager is the only component aware of plugin implementations.

---

# **Plugin Execution Flow**

flowchart TD

Repository

\--\>

Framework

\--\>

Plugin Manager

\--\>

Plugin

\--\>

Analysis

\--\>

Compliance Engine

\--\>

Gap Detection

\--\>

Instrumentation Planner

\--\>

Validation

\--\>

Reports

---

# **Design Principles**

The Plugin SDK should be:

* Modular  
* Extensible  
* Loosely Coupled  
* Versioned  
* Configuration-Driven  
* Independently Testable  
* Fault Tolerant  
* Plugin Isolated  
* Governance Agnostic

---

# **Future Plugin Examples**

* Cost Instrumentation  
* Logging Compliance  
* Security Compliance  
* Metrics Compliance  
* Observability Compliance  
* Documentation Compliance  
* Dependency Compliance  
* Performance Compliance  
* API Governance

Any new governance module should require only a new plugin implementation without changing the core framework.

---

# **Final Architecture**

flowchart TD

Repository

\--\>

Core Framework

\--\>

Plugin Manager

Plugin Manager

\--\>

Cost Plugin

Plugin Manager

\--\>

Logging Plugin

Plugin Manager

\--\>

Security Plugin

Plugin Manager

\--\>

Metrics Plugin

Plugin Manager

\--\>

Observability Plugin

Plugin Manager

\--\>

Future Plugins

Future Plugins

\--\>

Rule Engine

\--\>

Gap Detection

\--\>

Planner

\--\>

Patch Generator

\--\>

Validation

\--\>

Reports

This completes the architecture of the **Repository Governance Framework**. With the Data Models, Rule Engine, Plugin SDK, and Core Components defined, the design is ready to move into implementation planning and development.

# Phase 4 — Component APIs & Interfaces Design

# **Phase 4 — Component APIs & Interfaces Design**

# **Overview**

The Repository Governance Framework is composed of independent components that communicate through well-defined interfaces.

Instead of tightly coupling components, each component exposes a public API and exchanges strongly typed Data Models.

This architecture ensures:

* Loose coupling  
* High maintainability  
* Easy testing  
* Independent component development  
* Future extensibility

Every component should behave like an independent service with clearly defined inputs and outputs.

---

# **Design Principles**

Every component must:

* Accept strongly typed Data Models  
* Return strongly typed Data Models  
* Never modify input models directly  
* Be deterministic wherever possible  
* Be independently testable  
* Be replaceable without affecting other components

---

# **Component Communication**

flowchart LR

RepositoryScanner

\--\>

ASTAnalyzer

\--\>

DependencyAnalyzer

\--\>

CallGraphBuilder

\--\>

PatternLearningEngine

\--\>

ComplianceEngine

\--\>

GapDetectionEngine

\--\>

InstrumentationPlanner

\--\>

ContextPropagationEngine

\--\>

PatchGenerator

\--\>

ValidationEngine

\--\>

ReportGenerator

Each arrow represents an API contract.

---

# **Standard Component Interface**

Every component should expose a common lifecycle.

initialize()

execute()

validate()

cleanup()

The Orchestrator interacts with every component using the same interface.

---

# **Component Contracts**

## **Repository Scanner**

### **Input**

Repository Path

Repository URL

Zip File

### **Output**

RepositoryManifest

---

## **AST Analyzer**

### **Input**

RepositoryManifest

### **Output**

ASTIndex

---

## **Dependency Analyzer**

### **Input**

ASTIndex

### **Output**

DependencyInventory

---

## **Call Graph Builder**

### **Input**

ASTIndex

DependencyInventory

### **Output**

CallGraph

---

## **Pattern Learning Engine**

### **Input**

RepositoryManifest

ASTIndex

CallGraph

### **Output**

RepositoryConvention

SemanticCache

---

## **Paid Service Detector**

### **Input**

DependencyInventory

CallGraph

### **Output**

ProviderUsage\[\]

---

## **Compliance Engine**

### **Input**

ExecutionContext

ProviderUsage

RuleRegistry

### **Output**

ComplianceResult

Violation\[\]

---

## **Gap Detection Engine**

### **Input**

ComplianceResult

### **Output**

Gap\[\]

---

## **Instrumentation Planner**

### **Input**

Gap\[\]

ExecutionContext

### **Output**

PatchPlan

---

## **Context Propagation Engine**

### **Input**

PatchPlan

CallGraph

### **Output**

Updated PatchPlan

---

## **Patch Generator**

### **Input**

PatchPlan

### **Output**

PatchResult

Git Diff

---

## **Validation Engine**

### **Input**

PatchResult

### **Output**

ValidationReport

---

## **Report Generator**

### **Input**

ValidationReport

ComplianceReport

### **Output**

RepositoryReport

---

## **Coverage Dashboard**

### **Input**

RepositoryReport

### **Output**

DashboardMetrics

---

## **PR Review Bot**

### **Input**

Git Diff

ValidationReport

### **Output**

PR Comments

Merge Recommendation

---

# **API Sequence**

sequenceDiagram

RepositoryScanner-\>\>ASTAnalyzer: RepositoryManifest

ASTAnalyzer-\>\>DependencyAnalyzer: ASTIndex

DependencyAnalyzer-\>\>CallGraphBuilder: DependencyInventory

CallGraphBuilder-\>\>PatternLearningEngine: CallGraph

PatternLearningEngine-\>\>ComplianceEngine: RepositoryConvention

ComplianceEngine-\>\>GapDetectionEngine: ComplianceResult

GapDetectionEngine-\>\>InstrumentationPlanner: GapList

InstrumentationPlanner-\>\>ContextPropagationEngine: PatchPlan

ContextPropagationEngine-\>\>PatchGenerator: Updated PatchPlan

PatchGenerator-\>\>ValidationEngine: PatchResult

ValidationEngine-\>\>ReportGenerator: ValidationReport

---

# **Error Contract**

Every component should return a standardized result.

Example

Status

Success

Failure

Warnings

Execution Time

Errors

Output Model

This prevents component-specific error handling.

---

# **Async vs Sync**

| Component | Sync | Async |
| ----- | ----- | ----- |
| Repository Scanner | ✅ |  |
| AST Analyzer | ✅ |  |
| Dependency Analyzer | ✅ |  |
| Call Graph Builder | ✅ |  |
| Pattern Learning | ✅ |  |
| Paid Service Detector | ✅ |  |
| Compliance Engine | ✅ |  |
| Gap Detection | ✅ |  |
| Instrumentation Planner | ✅ |  |
| Context Propagation | ✅ |  |
| Patch Generator | ✅ |  |
| Validation Engine | ✅ |  |
| Report Generator | ✅ |  |
| Coverage Dashboard |  | ✅ |
| PR Review Bot |  | ✅ |

Background services (Dashboard & PR Bot) should be asynchronous; analysis pipeline components remain synchronous.

---

# **Component Dependency Graph**

flowchart TD

RepositoryScanner

\--\>

ASTAnalyzer

\--\>

DependencyAnalyzer

\--\>

CallGraphBuilder

\--\>

PatternLearningEngine

\--\>

PaidServiceDetector

\--\>

ComplianceEngine

\--\>

GapDetectionEngine

\--\>

InstrumentationPlanner

\--\>

ContextPropagationEngine

\--\>

PatchGenerator

\--\>

ValidationEngine

\--\>

ReportGenerator

ReportGenerator

\--\>

CoverageDashboard

ReportGenerator

\--\>

PRReviewBot

---

# **Design Principles**

Every component must:

* Be stateless where possible.  
* Accept typed models only.  
* Never communicate directly with another component except through defined interfaces.  
* Be independently testable.  
* Be replaceable without affecting the rest of the framework.  
* Produce deterministic outputs for identical inputs.

---

# **Final Outcome**

With this document complete, the Repository Governance Framework now has:

* ✅ Core Architecture  
* ✅ Operating Modes  
* ✅ Core Components  
* ✅ Data Models  
* ✅ Rule Engine  
* ✅ Plugin SDK  
* ✅ Component APIs & Interfaces

The architecture is now fully specified and ready for implementation.

# Phase 5 — Project Structure & Package Design

# **Phase 5 — Project Structure & Package Design**

### **1\. Repository Folder Structure**

repository-governance-framework/

├── src/  
│  
├── framework/  
│   ├── orchestrator/  
│   ├── scanner/  
│   ├── ast/  
│   ├── dependency/  
│   ├── callgraph/  
│   ├── learning/  
│   ├── compliance/  
│   ├── gap\_detection/  
│   ├── planner/  
│   ├── context/  
│   ├── patch/  
│   ├── validation/  
│   ├── reporting/  
│   ├── dashboard/  
│   ├── plugins/  
│   ├── rules/  
│   ├── cache/  
│   ├── models/  
│   ├── interfaces/  
│   ├── services/  
│   ├── utils/  
│   └── config/  
│  
├── plugins/  
│   ├── cost/  
│   ├── logging/  
│   ├── metrics/  
│   ├── security/  
│   ├── observability/  
│   └── documentation/  
│  
├── tests/  
│   ├── unit/  
│   ├── integration/  
│   ├── repositories/  
│   └── fixtures/  
│  
├── configs/  
├── examples/  
├── docs/  
└── scripts/

---

# **Phase 6 — Python Package Layout**

Every package should have its own API.

Example

framework/

scanner/  
    scanner.py  
    workspace.py  
    language\_detector.py  
    framework\_detector.py

ast/  
    parser.py  
    visitor.py  
    symbol\_table.py

dependency/  
    analyzer.py  
    provider\_detector.py

planner/  
    planner.py  
    helper\_propagation.py  
    patch\_builder.py

validation/  
    syntax.py  
    ast\_validator.py  
    compliance\_validator.py

---

# **Phase 7 — Class Diagram**

Example

RepositoryScanner

ASTAnalyzer

DependencyAnalyzer

CallGraphBuilder

PatternLearningEngine

ComplianceEngine

GapDetectionEngine

InstrumentationPlanner

ContextPropagationEngine

PatchGenerator

ValidationEngine

ReportGenerator

PluginManager

RuleEngine

SemanticCache

ExecutionContext

RepositoryManifest

Each class gets

Responsibilities

Public Methods

Private Methods

Dependencies

Inputs

Outputs

---

# **Phase 8 — Interface / ABC Design**

Example

Analyzer

initialize()

execute()

validate()

cleanup()

Plugin

initialize()

register\_rules()

analyze()

plan()

validate()

report()

shutdown()

Rule

prepare()

evaluate()

execute()

result()

Validator

validate()

generate\_report()

Everything depends on interfaces rather than implementations.

---

# **Phase 9 — Data Models**

Implement every model as

Pydantic BaseModel

or

@dataclass(frozen=True)

Example

RepositoryManifest

RepositoryMetadata

FileMetadata

DirectoryMetadata

ASTIndex

ASTNode

FunctionNode

Provider

ProviderUsage

CallGraph

ExecutionContext

SemanticCache

RuleResult

ComplianceResult

Gap

PatchPlan

ValidationReport

RepositoryReport

These correspond directly to the architecture you've already documented.

---

# **Phase 10 — YAML Schemas**

Every plugin owns YAML.

Example

plugins/

cost/

rules/

COST\_001.yaml

COST\_002.yaml

Rule schema

id:  
name:  
plugin:  
severity:  
priority:  
depends\_on:  
conditions:  
actions:  
validator:

Plugin schema

plugin:  
version:  
author:  
framework\_version:  
capabilities:

Configuration schema

instrumentation:  
logging:  
pricing:  
providers:

---

# **Phase 11 — Configuration System**

framework.yaml

plugins.yaml

providers.yaml

instrumentation.yaml

logging.yaml

pricing.yaml

cache.yaml

llm.yaml

confidence.yaml

dashboard.yaml

Everything configurable.

Nothing hardcoded.

---

# **Phase 12 — Dependency Injection**

Instead of

ComplianceEngine()

construct

ComplianceEngine(  
    rule\_engine,  
    plugin\_manager,  
    cache,  
    config  
)

Then create

Container

↓

RepositoryScanner

↓

ASTAnalyzer

↓

DependencyAnalyzer

↓

...

Single place where objects are wired.

---

# **Phase 13 — Orchestrator**

Pseudo flow

load config

↓

discover plugins

↓

scan repository

↓

build AST

↓

build dependencies

↓

build call graph

↓

learn conventions

↓

execute rules

↓

detect gaps

↓

generate plan

↓

propagate context

↓

generate patches

↓

validate

↓

report

One orchestrator controls the entire execution.

---

# **Phase 14 — Unit Tests**

Every component independently tested.

RepositoryScanner

ASTAnalyzer

DependencyAnalyzer

CallGraphBuilder

ComplianceEngine

Planner

PatchGenerator

Validator

ReportGenerator

PluginManager

RuleEngine

Target

90%+

coverage

---

# **Phase 15 — Integration Tests**

Test complete pipelines.

Examples

Repository

↓

Bootstrap

↓

PASS

Repository

↓

Incremental

↓

PASS

Repository

↓

Audit

↓

PASS

Repository

↓

PR Review

↓

PASS

Repository

↓

Learning

↓

PASS

Also test

* Multiple plugins  
* Plugin failures  
* Invalid rules  
* Circular rule dependencies  
* Duplicate instrumentation  
* Cache reuse  
* Idempotency  
* Conflict resolution  
* Rollback scenarios

---

# \# Phase 5 —
# Phase 5 — Project Structure & Package Design (Part 2)

This phase completes the implementation architecture by defining execution workflows, exception handling, plugin lifecycle, performance requirements, and security boundaries.

---

# Phase 15 — Detailed Execution Workflows

The framework contains multiple execution paths depending on how it is invoked.

---

## 1. Bootstrap Repository Workflow

Purpose

First-time repository migration.

```mermaid
sequenceDiagram

participant Dev as Developer
participant Orch as Orchestrator
participant Scan as RepositoryScanner
participant AST as ASTAnalyzer
participant Dep as DependencyAnalyzer
participant Call as CallGraphBuilder
participant Learn as PatternLearningEngine
participant Rule as ComplianceEngine
participant Gap as GapDetectionEngine
participant Plan as InstrumentationPlanner
participant Context as ContextPropagationEngine
participant Patch as PatchGenerator
participant Validate as ValidationEngine
participant Report as ReportGenerator

Dev->>Orch: Scan Repository

Orch->>Scan: Discover repository
Scan-->>Orch: RepositoryManifest

Orch->>AST: Parse repository
AST-->>Orch: ASTIndex

Orch->>Dep: Analyze dependencies
Dep-->>Orch: DependencyInventory

Orch->>Call: Build call graph
Call-->>Orch: CallGraph

Orch->>Learn: Learn repository conventions
Learn-->>Orch: RepositoryConvention

Orch->>Rule: Execute governance rules
Rule-->>Orch: ComplianceResult

Orch->>Gap: Detect missing instrumentation
Gap-->>Orch: GapList

Orch->>Plan: Generate PatchPlan
Plan-->>Orch: PatchPlan

Orch->>Context: Propagate context
Context-->>Orch: Updated PatchPlan

Orch->>Patch: Generate patches
Patch-->>Orch: PatchResult

Orch->>Validate: Validate repository
Validate-->>Orch: ValidationReport

Orch->>Report: Generate report
Report-->>Dev: Migration Report
```

---

## 2. Incremental Pull Request Workflow

Purpose

Analyze only changed code.

```mermaid
sequenceDiagram

Developer->>Orchestrator: Pull Request

Orchestrator->>Git: Changed Files

Git-->>Orchestrator: Diff

Orchestrator->>RepositoryScanner: Scan changed files

RepositoryScanner-->>Orchestrator: RepositoryManifest

Orchestrator->>ASTAnalyzer: Parse changed files

ASTAnalyzer-->>Orchestrator: ASTIndex

Orchestrator->>ComplianceEngine: Execute rules

ComplianceEngine-->>Orchestrator: Violations

Orchestrator->>PatchGenerator: Generate fixes

PatchGenerator-->>Orchestrator: Git Diff

Orchestrator->>ValidationEngine: Validate

ValidationEngine-->>Orchestrator: ValidationReport

Orchestrator->>PRReviewBot: Publish review
```

---

## 3. Learning Workflow

Purpose

Understand repository conventions.

```mermaid
sequenceDiagram

RepositoryScanner->>PatternLearningEngine: RepositoryManifest

ASTAnalyzer->>PatternLearningEngine: ASTIndex

CallGraphBuilder->>PatternLearningEngine: CallGraph

PatternLearningEngine->>SemanticCache: Store conventions

SemanticCache-->>PatternLearningEngine: Cached knowledge
```

---

## 4. LLM Classification Workflow

Purpose

Infer business semantics only when deterministic analysis cannot.

```mermaid
sequenceDiagram

PaidServiceDetector->>LLMClassifier: Local Context

LLMClassifier->>Claude: Feature Classification

Claude-->>LLMClassifier: feature_name

LLMClassifier-->>SemanticCache: Store result

LLMClassifier-->>PatchGenerator: Business metadata
```

---

## 5. Validation Workflow

Purpose

Ensure generated patches are safe.

```mermaid
sequenceDiagram

PatchGenerator->>ValidationEngine: PatchResult

ValidationEngine->>SyntaxValidator: Python syntax

ValidationEngine->>ASTValidator: AST integrity

ValidationEngine->>RuleValidator: Governance compliance

ValidationEngine->>ImportValidator: Imports

ValidationEngine->>DuplicateValidator: Instrumentation

ValidationEngine-->>ReportGenerator: ValidationReport
```

---

# Phase 16 — Error & Exception Hierarchy

Every framework component must raise typed exceptions.

Never raise generic Exception directly.

---

## Base Exception

```python
class GovernanceError(Exception):
    """Base framework exception."""
```

---

## Scanner

```text
RepositoryNotFoundError
UnsupportedRepositoryError
InvalidRepositoryStructureError
```

---

## AST

```text
ParserInitializationError
ASTParsingError
UnsupportedLanguageError
SyntaxTreeCorruptedError
```

---

## Dependency

```text
DependencyResolutionError
UnknownProviderError
CircularDependencyError
```

---

## Learning

```text
PatternLearningError
ConventionInferenceError
SemanticCacheError
```

---

## Compliance

```text
RuleExecutionError
InvalidRuleConfiguration
PluginRuleConflictError
```

---

## Planning

```text
GapDetectionError
PatchPlanningError
ContextPropagationError
```

---

## Patch Generation

```text
PatchGenerationError
UnsupportedTransformationError
CallSiteUpdateError
```

---

## Validation

```text
SyntaxValidationError
ImportValidationError
ASTValidationError
DuplicateInstrumentationError
```

---

## Reporting

```text
ReportGenerationError
DashboardSerializationError
```

---

## Error Response Contract

Every component returns

```text
status

success

failure

warnings

execution_time

error_type

error_message

stack_trace

output_model
```

---

# Phase 17 — Plugin Lifecycle & Versioning

Plugins behave like independent modules.

---

## Lifecycle

```text
Discover

↓

Load

↓

Initialize

↓

Validate Configuration

↓

Register Rules

↓

Analyze Repository

↓

Generate Patch

↓

Validate

↓

Report

↓

Shutdown
```

---

## Plugin Interface

```python
initialize()

register_rules()

analyze()

plan()

generate_patch()

validate()

report()

shutdown()
```

---

## Versioning

Every plugin follows Semantic Versioning.

```text
MAJOR.MINOR.PATCH

Example

1.0.0
1.3.2
2.1.0
```

---

## Compatibility

Each plugin declares

```yaml
plugin: cost

version: 2.1.0

framework_version: >=1.0.0

python: >=3.11

api_version: v1
```

---

## Plugin States

```text
Discovered

Loaded

Initialized

Running

Completed

Failed

Disabled
```

---

## Plugin Isolation

Each plugin

- Own dependencies
- Own configuration
- Own rules
- Own validators
- Own reports

No plugin communicates directly with another plugin.

Only the Orchestrator coordinates execution.

---

# Phase 18 — Performance & Scalability Targets

The framework must scale from small repositories to enterprise monorepos.

---

## Repository Size

| Repository | Target |
|------------|--------|
| Small | < 1,000 files |
| Medium | 1,000–10,000 files |
| Large | 10,000–100,000 files |
| Enterprise | 100,000+ files |

---

## Performance Targets

| Component | Target |
|------------|--------|
| Repository Scan | < 5 s / 10k files |
| AST Parsing | < 50 ms per file |
| Dependency Analysis | Linear O(n) |
| Call Graph | Linear O(n) |
| Rule Execution | < 2 ms per rule |
| Patch Generation | < 100 ms per file |
| Validation | < 50 ms per file |

---

## Parallel Execution

Safe to parallelize

- Repository scanning
- AST parsing
- Dependency analysis
- Rule evaluation
- Validation

Must remain sequential

- Context propagation
- Patch generation
- Final reporting

---

## Cache Strategy

Cache

- Repository metadata
- AST
- Call graph
- Semantic classification
- Rule results

Cache invalidation

- File hash changes
- Rule version changes
- Plugin version changes
- Configuration changes

---

## Memory Targets

| Repository | RAM |
|------------|-----|
| Small | < 500 MB |
| Medium | < 2 GB |
| Large | < 8 GB |

---

## Timeout Policy

| Operation | Timeout |
|-----------|---------|
| Repository Scan | 5 min |
| AST Parsing | 30 s |
| Rule Engine | 2 min |
| LLM Classification | 30 s |
| Patch Generation | 5 min |
| Validation | 5 min |

---

# Phase 19 — Security Model

Security is enforced at every layer.

---

## Principle of Least Privilege

Components only receive

- Required models
- Required configuration
- Required permissions

Nothing more.

---

## Repository Isolation

Analysis occurs inside an isolated workspace.

The original repository is never modified directly.

Generated patches are applied only after successful validation.

---

## Secret Handling

Secrets

- API keys
- Tokens
- Credentials
- Environment variables

Must never

- Appear in logs
- Be sent to LLMs
- Be included in reports
- Be written to cache

Secrets are resolved only through the configured secret provider.

---

## LLM Safety

Never send

- Entire repository
- API keys
- Customer data
- Secrets
- Large files

Only send

- File path
- Function name
- Local code window
- Business context

---

## Plugin Sandboxing

Plugins

- Cannot modify framework internals
- Cannot access other plugin state
- Cannot bypass validation
- Cannot modify configuration directly

All interactions occur through public interfaces.

---

## Audit Logging

Every execution records

- Repository ID
- Plugin
- Rule ID
- Timestamp
- Modified files
- Validation result
- Execution duration
- Errors

The audit log must be immutable.

---

## Security Validation

Before applying patches

Validate

- Syntax
- AST integrity
- Import safety
- Duplicate instrumentation
- Path traversal
- Unauthorized file modification

Only fully validated patches may be applied.

---

# Final Outcome

With Phase 5 (Part 2), the Repository Governance Framework is now fully specified with:

- ✅ Detailed execution workflows
- ✅ Component sequence diagrams
- ✅ Standardized exception hierarchy
- ✅ Plugin lifecycle and versioning
- ✅ Performance and scalability targets
- ✅ Caching and concurrency strategy
- ✅ Security architecture
- ✅ Secret management
- ✅ Plugin isolation
- ✅ Audit logging
- ✅ Validation gates

The framework is now implementation-ready with architectural, operational, and security specifications.
# Price estimate

### **Claude (My Recommendation)**

* **Model:** Claude Sonnet 4  
* **Reason:** Better at code understanding, less hallucination, more consistent for refactoring.  
* **Context sent:** 30–100 LOC per ambiguous function.  
* **Estimated cost:**  
  * Full bootstrap (entire repo): **\~$0.50–3**  
  * Incremental PR (5–20 changed files): **\~$0.02–0.20**  
  * Audit mode: **\~$0–0.10** (most work is AST-based)

### **GPT**

* **Model:** GPT-5 or GPT-4.1  
* **Reason:** Good, but tends to infer business semantics more aggressively unless prompted carefully.  
* **Estimated cost:**  
  * Full bootstrap: **\~$1–5**  
  * Incremental PR: **\~$0.05–0.30**

### **Best Strategy**

* ✅ AST/static analysis for **95%** of the work (free).  
* ✅ Claude only for semantic decisions.  
* ✅ Cache results (semantic cache) so unchanged functions never hit the LLM again.

[image1]: <data:image/png;base64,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dQuFvMi2V9huChBaQHIEH5/18oeWtw8Lrufn3+/VDK0a+79oQ6vxgrcZ7CG0Gsh2aMkdg/N172a0vB2O8+pQru/+627X+dp5Vaa2rX62/3L+GS/9FZz/VWcUCC0gOYKPz3oFQ8vd78h/8/m8tn/T9zO9Cy13X+Xt39p8L0CN0Cru87wway9fRn/Bmnd/XjC0SvtL93qZ18m/v9Rn5qISvM1gD6HVQLZCq+AqPzgz3ljBe1CreCqPe68QfQ9qtaPJlf+V63hB5YWWb+dUupzanryc3NkUdyD5bNYZU9czZ17/OhBaQHIEH5/16im0/BFSf2j5Z7a8F4vB0PJeyDqc/WOm8iHIaqEVPApRvs7679Gmfu5twW3WKXibwR5Cq4FshZYxXuXB6802+V8x6VHmRpi7w5Hb0QPOF1qBy3mvzIo7rryz86oYZREgtIDkCD4+6xUMLTeG1IyWL2z6Hlruvsz3YrWkWmgF95MytHxB5eoxtJyZLf91JrSaCaHVQPGHlqPWOVpyG+76mZx+LoTz4Pd2eF5ouT9bv1z55xe37Y37d3ZRIbSA5Ag+PuvlCy0tWnoTWur0CG3m3h9a3kyUbx8lf5Z+eoU+Ex+Ip/IRAW1GLKe9KPVdz3Jg+U+j8H5PQquZEFoN1KjQUocMiw9cX2i1ua/Qcv5DkLniDkc7QVTubHzb1eIqeDlvvXZvJ1mMropT63UitIDkCD4+6+WfPfJipzehVT7ntLhchpATTu429f2a/vPk+V/u9t3La+dglS9fKO8n9e3KSHP3fe6Y2pZvJqu9wu9GaDUTQquBIg+tFkZoAckRfHwieYK3GewhtBqI0IoOoQUkR/DxieQJ3mawh9BqIEIrOoQWkBzBxyeSJ3ibwR5Cq4EIregQWkByBB+fSJ7gbQZ7CK0GIrSiQ2gByRF8fCJ5grcZ7CG0GojQig6hBSRH8PGJ5AneZrCH0GogQis6hBaQHMHHJ5IneJvBHkKrgQit6BBaQHIEH59InuBtBnsIrQYitKJDaAHJEXx8InmCtxnsIbQaiNCKDqEFJEfw8YnkCd5msIfQaiBCKzqEFpAcwccnkid4m8EeQquBCK3oEFpAcgQfn0ie4G0GewitBiK0okNoAckRfHwieYK3GewhtBpIhtbNI0ciAhs3biK0gIQIPj6RPMHbDPYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJYQWgAAAJb8/9eBt+BDDv8TAAAAAElFTkSuQmCC>

[image2]: <data:image/png;base64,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>

[image3]: <data:image/png;base64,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>

[image4]: <data:image/png;base64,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AMpGCDFULvnCVebYsWPiopnl+S370mcniYt18pOZ9WpVhizzU6MBGZjE+mnHj0n79GVlvHXsXp8aHTyE8WOJWLduh9oxbG9Tbxwvvk38/OQHijrPQeMcuswsbT/7+c/NoUOHxesPaCCEGDrBBfLOu+4SF0/0YodzeC1ctMjUNmwUrz2ggRBi6CytvsrvITwt7oRw//795p7/fkC89oAGQoih8/kpX+W3T5wWN0IY/BzZev0N8boDWgghhlJtwyazePFicRGF+7Zv325mzporXnNACyHEUDr7vMsas8I3xUUUbvu3f/93c/AgH5LBcCGEGFozZ881W7ZsERdTuOvw4bq56Ue/EK81oIkQYqht2bLVzJ07V1xQ4Z5NmzaZefMXitcY0EYIMfSCb7BftGiRuLDCHdu2bTMrV68Try0wDAghnLB581azYMECcYHF8Fu/foP5f398XLymwLAghHDG5s3bwl/dY19oMZxuvfVWc+jQIbNw0UvitQSGCSGEU2Y9O8+8++67Zvny5eLCi+Fw9TXXhB9yCn6W6B3/8RvxGgLDhhDCOX/7sc+azVu2mbeOHzcbN240Dz74oLgYo1wXX3KJefKpp8LvEQwCuOyV18TrBgwrQghnffr8y8zCRUvNkSNHzfFGFIMf27V161azbt06s3LlyjCSLWvWrk18vX79+sTXaesEgh/1Fv96w4YNfa3XEvw2eXssbd1wv2vWiPFA2vG6jsf2Ez9+1v6D58se62X16tXhdtu2bTcHDhwIv+dz95495i/PzBavEzDsCCFGwqRzppg77/19eOu0+tKr5pVXXzfrahvbXl+5JvH1mrW1xNfhOitWi7EV9nZr1jfWS46lrdeyeo08zoqVa8VYuN+MfWTtO2s8/jhWr16XOh63cpU8n5a169aLscDy11aZJdWXzdPTnzPT/vUu8XoALiGEAACvEUIAgNcIIQDAa4QQAOA1QggA8BohBAB4jRACALxGCAEAXiOEAACvEUIAgNcIIQDAa4QQAOA1QggA8BohBAB4jRACALxGCAEAXiOEAACvEUIAgNcIIQDAa4QQAOA1QggA8BohBAB4jRACALxGCAEAXiOEAACvEUIAgNcIIQDAa4QQAOA1QggA8BohBAB4jRACALxGCAEAXiOEAACvEUIAgNcIIQDAa4QQAOA1QggA8BohBAB4jRACALxGCAEAXiOEAACvEUIAgNcIIQDAa4QQAOA1QggA8BohBAB4jRACALxGCAEAXiOEAACvEUIAgNcIIQDAa4QQAOA1QggA8BohBAB4jRACALxGCAEAXiOEAACvEUIAgNcIIQDAa4QQAOA1QggA8BohBAB47f8DZxj+fvCfVhMAAAAASUVORK5CYII=>