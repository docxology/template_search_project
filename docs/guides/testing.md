# Testing

CI (`.github/workflows/ci.yml`) checks lockfile consistency, output freshness, offline pipeline determinism, pytest with coverage, and offline review gates.

Run the local test checks with:

```bash
uv run pytest tests --cov=src --cov-branch --cov-fail-under=90
```

Keep tests deterministic, offline, and based on real files or crafted temporary fixtures.
