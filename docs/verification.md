# Verification — template_search_project

Run these commands from a clean checkout with Python 3.14, uv, and Pandoc.
The first sync needs access to the SDK revision pinned in `uv.lock` or an
existing local cache. The analysis uses the bundled offline corpus.

```bash
uv lock --check --offline
uv sync --extra dev --locked
uv run --no-sync python scripts/check_output_freshness.py
uv run --no-sync python scripts/run_search_pipeline.py --no-llm
uv run --no-sync pytest tests --cov=src --cov-branch --cov-fail-under=90
uv run --no-sync python scripts/review --project-root "$PWD"
```

The [CI workflow](../.github/workflows/ci.yml) checks the offline pipeline
and enforces the coverage floor. The [manuscript workflow](../.github/workflows/manuscript-validation.yml)
checks Markdown rendering and output hashes. See [the rendering guide](rendering_pipeline.md)
for the separate PDF and HTML build.

## Version and publication checks

The planned development version `2026.12.31` must match the package, lock,
changelog, and intended manuscript edition. In a checkout containing the
published tag, verify the historical files with the following command.

```bash
git diff --exit-code v0.1 -- CITATION.cff codemeta.json .zenodo.json
```

See [versioning and releases](guides/versioning-and-releases.md) for the
edition identified by each DOI.
