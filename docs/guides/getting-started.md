# Getting started

A configurable, reproducible literature-search → BibTeX → LLM-synthesis pipeline built on infrastructure/search, infrastructure/reference, and infrastructure/llm.

## Install and run local checks

```bash
uv sync --extra dev
```

## Verification

```bash
uv run pytest tests --cov=src --cov-branch --cov-fail-under=90
```

Inspect [../verification.md](../verification.md) for what each check proves and
[../repository-standard.md](../repository-standard.md) for the repository
contract. See [../README.md](../README.md) for the documentation front door.
