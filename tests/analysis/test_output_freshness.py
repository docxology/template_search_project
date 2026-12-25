"""Tests for committed-output freshness detection."""

from __future__ import annotations

from pathlib import Path

from template_search_project.analysis.output_freshness import (
    check_output_freshness,
    compare_output_trees,
)


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_compare_output_trees_reports_drift_and_missing(tmp_path: Path) -> None:
    committed = tmp_path / "committed"
    fresh = tmp_path / "fresh"
    _write(committed / "output" / "corpus.json", '{"papers": 1}')
    _write(fresh / "output" / "corpus.json", '{"papers": 2}')
    _write(committed / "output" / "manuscript" / "00_abstract.md", "same")
    _write(fresh / "output" / "manuscript" / "00_abstract.md", "same")
    _write(fresh / "output" / "reading_report.md", "new file")

    result = compare_output_trees(committed, fresh)
    assert result.fresh is False
    assert result.drifted == ["output/corpus.json", "output/reading_report.md"]
    assert "output/manuscript/00_abstract.md" in result.checked


def test_compare_output_trees_allows_platform_dependent_png_bytes(tmp_path: Path) -> None:
    committed = tmp_path / "committed"
    fresh = tmp_path / "fresh"
    (committed / "output" / "figures").mkdir(parents=True)
    (fresh / "output" / "figures").mkdir(parents=True)
    (committed / "output" / "figures" / "papers_per_source.png").write_bytes(b"macos")
    (fresh / "output" / "figures" / "papers_per_source.png").write_bytes(b"linux")

    result = compare_output_trees(committed, fresh)
    assert result.fresh is True
    assert result.checked == ["output/figures/papers_per_source.png"]

    (fresh / "output" / "figures" / "papers_per_source.png").unlink()
    missing = compare_output_trees(committed, fresh)
    assert missing.drifted == ["output/figures/papers_per_source.png"]


def test_check_output_freshness_runs_producers_in_temp_project(tmp_path: Path) -> None:
    root = tmp_path / "project"
    _write(root / "docs" / "manuscript" / "config.yaml", "paper:\n  title: test\n")
    _write(root / "data" / "corpus.json", "[]")

    producer = (
        "import argparse\n"
        "from pathlib import Path\n"
        "p = argparse.ArgumentParser()\n"
        "p.add_argument('--project-root', default='.')\n"
        "p.add_argument('--no-llm', action='store_true')\n"
        "a, _ = p.parse_known_args()\n"
        "root = Path(a.project_root)\n"
        "(root / 'output').mkdir(parents=True, exist_ok=True)\n"
        "(root / 'output' / 'corpus.json').write_text('stable', encoding='utf-8')\n"
    )
    for name in ("run_search_pipeline.py", "y_generate_search_figures.py", "z_generate_manuscript_variables.py"):
        _write(root / "scripts" / name, producer)

    _write(root / "output" / "corpus.json", "stable")
    result = check_output_freshness(root)
    assert result.fresh is True
    assert result.checked == ["output/corpus.json"]

    _write(root / "output" / "corpus.json", "stale")
    stale_result = check_output_freshness(root)
    assert stale_result.fresh is False
    assert stale_result.drifted == ["output/corpus.json"]
