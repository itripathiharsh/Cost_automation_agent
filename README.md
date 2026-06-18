# Repository Governance Agent Framework

The Repository Governance Agent Framework is a pluggable compliance engine designed to scan repositories and enforce software engineering governance standards. It learns local conventions and automates code instrumentation using AST-based modifications (LibCST) coupled with targeted LLM assistance for semantic classification.

---

## Architecture Summary
The framework is designed around an **AST-first hybrid architecture**:
1. **Repository Scanner**: Discovers workspace folder layout and file manifests.
2. **AST Analyzer**: Deterministically builds syntax trees and class/function symbol tables.
3. **Dependency Analyzer**: Extracts package details and paid service provider listings.
4. **Call Graph Builder**: Builds function call hierarchies to trace propagation routes.
5. **Pattern Learning Engine**: Infers naming and logging styles without hardcoded rules.
6. **Compliance Engine**: Evaluates code paths topological against config rules DAGs.
7. **Gap Detection Engine**: Detects rule violations and compiles repair instructions.
8. **Orchestrator**: Wire components via a central DI container and coordinates execution flow.

---

## Folder Structure
```
repository-governance-framework/
├── configs/                  # Global and plugin-specific config configurations
├── docs/                     # Technical specifications and design documents
├── examples/                 # Integration test examples and codebase fixtures
├── scripts/                  # Automation scripts
├── src/
│   └── framework/
│       ├── config/           # Pydantic configuration loader
│       ├── interfaces/       # Abstract Base Class interfaces (ABC)
│       ├── models/           # Pydantic core data models (Manifest, AST, CallGraph)
│       ├── services/         # Dependency Injection container
│       ├── utils/            # Helper utilities and logger setup
│       ├── exceptions.py     # Component error classes
│       └── main.py           # CLI Bootstrapper
├── tests/
│   ├── unit/                 # Unit tests (models, container, exceptions)
│   └── integration/          # Integration pipelines
└── pyproject.toml            # Project packaging specification
```

---

## Installation & Setup

### Prerequisites
* Python 3.11+

### Environment Setup
1. Clone this repository or locate it in your environment:
   ```bash
   cd "d:/cost agent"
   ```
2. Set up virtual environment and install requirements:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   python -m pip install -r requirements.txt
   ```
3. Copy environment configuration:
   ```bash
   copy .env.example .env
   ```

---

## Running Tasks & Tests
For Windows, a PowerShell helper script is provided:

* **Run formatting**:
  ```powershell
  .\task_runner.ps1 format
  ```
* **Run static linting and type analysis**:
  ```powershell
  .\task_runner.ps1 lint
  ```
* **Run unit tests**:
  ```powershell
  .\task_runner.ps1 test
  ```
* **Run all verification tasks**:
  ```powershell
  .\task_runner.ps1 check-all
  ```
