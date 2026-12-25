# template_search_project/tests — Agent guide

## Purpose

Offline, no-mocks coverage of `src/`: config, pipeline (local backend + temp dirs), synthesis, report, figures, manuscript variables, and script smoke paths. Infrastructure HTTP behaviour is covered in `tests/infra_tests/`; this suite focuses on project orchestration. The deep-search enrichment control serves an invented PDF from an owned loopback `pytest-httpserver`, verifies exact cached bytes and extracted text, and replays without another request; it does not contact public providers.

## Running

From repository root:

```bash
uv run pytest tests/ \
  --cov=src \
  --cov-fail-under=90
```

Project-local `pyproject.toml` sets `fail_under = 90` for coverage reports when run with `--cov` from this directory context.

## Conventions

- Use `tmp_path`, real JSON/corpus snippets, and deterministic LLM callables.
- Subprocess tests invoke `scripts/*.py` with explicit `--project-root` when isolating outputs.

## See also

- [`../AGENTS.md`](../AGENTS.md)
- [`README.md`](README.md)
