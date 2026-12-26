# Verification — template_search_project

Run these checks from a clean checkout:

```bash
uv run pytest tests --cov=src --cov-branch --cov-fail-under=90
```

| Surface | Verified by |
| --- | --- |
| Tests | CI (`.github/workflows/ci.yml`) checks lockfile consistency, output freshness, offline pipeline determinism, pytest with coverage, and offline review gates. |
| Repository standard | `scripts/check_compliance.py --root .` from the docxology public repository standard tooling |
| Manuscript sources | every section listed in `docs/manuscript/config.yaml` exists, is non-empty, and contains no unresolved placeholders |
| Versioning | version `0.2.0` is aligned across `pyproject.toml`, `CITATION.cff`, `CHANGELOG.md`, and package metadata where present |

## Expected results

All commands above pass from a clean checkout. Record exact command output when
changing results, figures, or manuscript claims.
