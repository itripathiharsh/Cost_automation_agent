# Deployment Guide

## Production Running via CLI
Run scans directly on server:
```bash
pip install repository-governance-framework
framework scan /path/to/my/repo --config /app/configs/config.production.yaml
```

## Running inside CI/CD Pipelines
Add compliance verification to pre-commit hook or GitHub Actions step:
```yaml
- name: Run Governance Scan
  run: |
    pip install .
    framework validate .
    framework scan . --profile CI
```

## Docker Deployments
Use the pre-built Docker image:
```bash
docker build -t governance-framework .
docker run --rm -v $(pwd):/repo governance-framework scan /repo --config /repo/configs/config.production.yaml
```
