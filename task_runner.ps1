# PowerShell Task Runner for Windows (equivalent to Makefile)
# Usage: .\task_runner.ps1 <command>

param (
    [Parameter(Mandatory=$true)]
    [ValidateSet("format", "lint", "test", "check-all", "bootstrap")]
    [string]$Command
)

Write-Host "Running command: $Command" -ForegroundColor Cyan

switch ($Command) {
    "format" {
        Write-Host "Running Black code formatter..." -ForegroundColor Yellow
        python -m black src/ tests/
    }
    "lint" {
        Write-Host "Running Ruff linter checks..." -ForegroundColor Yellow
        python -m ruff check src/ tests/
        Write-Host "Running MyPy strict type checker..." -ForegroundColor Yellow
        python -m mypy src/
    }
    "test" {
        Write-Host "Running Pytest unit tests..." -ForegroundColor Yellow
        python -m pytest tests/
    }
    "check-all" {
        Write-Host "Format checking..." -ForegroundColor Yellow
        python -m black --check src/ tests/
        Write-Host "Linting..." -ForegroundColor Yellow
        python -m ruff check src/
        Write-Host "Type checking..." -ForegroundColor Yellow
        python -m mypy src/
        Write-Host "Running unit tests..." -ForegroundColor Yellow
        python -m pytest tests/
    }
    "bootstrap" {
        Write-Host "Installing environment dependencies..." -ForegroundColor Yellow
        python -m pip install -r requirements.txt
    }
}

Write-Host "Command completed successfully!" -ForegroundColor Green
