# CLI Reference

The command line tool `framework` supports multiple developer operations:

## Subcommands

### `scan`
Scan target codebase and prints rating, pass rate, and violations summary.
```bash
framework scan [repo_path] --config [config_yaml] --profile [profile_name]
```

### `validate`
Ensures rule configuration logic and repo files syntax are valid.
```bash
framework validate [repo_path]
```

### `plan`
Generate compliance correction diff plan.
```bash
framework plan [repo_path]
```

### `dry-run`
Simulates writing gap corrections and prints diff changes.
```bash
framework dry-run [repo_path]
```

### `report`
Run scans and exports summaries as HTML, Markdown, or JSON.
```bash
framework report [repo_path] --format json --output-dir ./reports
```

### `dashboard`
Generate interactive dashboard view.
```bash
framework dashboard [repo_path] --output-dir ./reports
```

### `plugins`
List loaded custom plugins.
```bash
framework plugins list
```

### `rules`
List registered rules.
```bash
framework rules list
```

### `benchmark`
Run execution speeds and memory overhead validation suite.
```bash
framework benchmark [repo_path] --output ./benchmark_report.md
```
