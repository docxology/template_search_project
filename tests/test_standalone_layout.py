"""Regression coverage for the standalone ``docs/manuscript`` layout."""

from __future__ import annotations

import re
from pathlib import Path

import yaml

from template_search_project.analysis.analysis import (
    check_determinism_artifacts,
    validate_bibliography_completeness,
    validate_variables_resolved,
)
from template_search_project.publish.config import manuscript_config_path, manuscript_dir

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_standalone_skill_links_stay_in_bounds() -> None:
    skill = PROJECT_ROOT / ".agents/skills/template-search-project/SKILL.md"
    targets = set(re.findall(r"\]\(([^)]+)\)", skill.read_text(encoding="utf-8")))
    upstream = "https://github.com/docxology/template/blob/main/"
    for name in (
        "infrastructure/search/monid/PRICING.md",
        "infrastructure/search/monid/SKILL.md",
        "projects/AGENTS.md",
    ):
        assert upstream + name in targets
    for target in targets:
        if not target.startswith("https://"):
            path = (skill.parent / target).resolve()
            assert path.is_relative_to(PROJECT_ROOT) and path.is_file(), target


def _docs_project(tmp_path: Path) -> Path:
    root = tmp_path / "proj"
    manuscript = root / "docs" / "manuscript"
    manuscript.mkdir(parents=True)
    (manuscript / "references.bib").write_text("@article{alpha,\n  title={A},\n}\n", encoding="utf-8")
    (manuscript / "01_intro.md").write_text("Cites [@alpha].\n", encoding="utf-8")
    (manuscript / "99_references.md").write_text("See bib.\n", encoding="utf-8")
    return root


def test_manuscript_dir_prefers_docs_and_falls_back(tmp_path: Path) -> None:
    root = _docs_project(tmp_path)
    assert manuscript_dir(root) == root / "docs" / "manuscript"
    assert manuscript_config_path(root) == root / "docs" / "manuscript" / "config.yaml"

    legacy = tmp_path / "legacy"
    (legacy / "manuscript").mkdir(parents=True)
    assert manuscript_dir(legacy) == legacy / "manuscript"


def test_review_stages_resolve_docs_manuscript(tmp_path: Path) -> None:
    root = _docs_project(tmp_path)
    assert validate_bibliography_completeness(root).status == "passed"
    assert validate_variables_resolved(root).status == "passed"


def test_determinism_check_reads_docs_config(tmp_path: Path) -> None:
    root = _docs_project(tmp_path)
    (root / "docs" / "manuscript" / "config.yaml").write_text(
        "llm:\n  seed: 42\n  temperature: 0.0\n",
        encoding="utf-8",
    )
    cache = root / "output" / "search" / "cache"
    cache.mkdir(parents=True)
    (cache / "search_x.json").write_text("{}", encoding="utf-8")
    (root / "output" / "run_summary.json").write_text('{"papers": 1}', encoding="utf-8")

    assert check_determinism_artifacts(root).status == "passed"


def test_real_standalone_checkout_uses_docs_manuscript() -> None:
    assert manuscript_dir(PROJECT_ROOT) == PROJECT_ROOT / "docs" / "manuscript"
    assert manuscript_config_path(PROJECT_ROOT).is_file()

    review = yaml.safe_load((PROJECT_ROOT / "review_config.yaml").read_text(encoding="utf-8"))
    stages = {stage["name"]: stage for stage in review["review"]["stages"]}
    args = stages["bibtex_validation"]["args"]
    assert args[0] == "docs/manuscript/references.bib"
    assert (PROJECT_ROOT / args[0]).is_file()
