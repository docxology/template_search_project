"""Direct-call tests for src.composition (no mocks; real files)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from template_search_project.pipeline.composition import compose_literature_review
from template_search_project.publish.config import DeepSearchConfig, ProjectConfig, SearchConfig


def _make_config(*, output_dir: str = "output/deep_search") -> ProjectConfig:
    return ProjectConfig(
        title="X",
        search=SearchConfig(query="x"),
        deep_search=DeepSearchConfig(
            enabled=True,
            keywords=["convex"],
            max_results_per_keyword=2,
            output_dir=output_dir,
            unified_bibtex_path="output/bibliography/references_deep.bib",
        ),
    )


def _seal(root: Path) -> None:
    from template_search_project.publish.deep_custody import begin_deep_producer, finish_deep_producer

    config = _make_config().deep_search
    finish_deep_producer(root, config, begin_deep_producer(config), root / "output" / "deep_search")


def _setup_iso_with_deep_search(tmp_path: Path) -> Path:
    """Build an isolated project root with a fake deep-search output set."""
    iso = tmp_path / "iso"
    iso.mkdir()
    (iso / "manuscript").mkdir()
    (iso / "output" / "bibliography").mkdir(parents=True)

    deep = iso / "output" / "deep_search"
    (deep / "convex" / "per_paper").mkdir(parents=True)
    aggregate = {
        "keywords": ["convex"],
        "unique_papers": [
            {
                "id": "doi:10.1/x",
                "title": "On Convexity",
                "authors": ["Alice", "Bob"],
                "year": 2020,
                "doi": "10.1/x",
                "url": "https://doi.org/10.1/x",
            }
        ],
        "citation_keys": {"doi:10.1/x": "alice2020convexity"},
    }
    (deep / "aggregate.json").write_text(json.dumps(aggregate), encoding="utf-8")
    (deep / "convex" / "papers.json").write_text(
        json.dumps(
            {
                "keyword": "convex",
                "papers": aggregate["unique_papers"],
                "per_source_counts": {"local": 1},
                "errors": {},
            }
        ),
        encoding="utf-8",
    )
    (deep / "convex" / "per_paper" / "doi_10.1_x.md").write_text(
        "# [alice2020convexity] — On Convexity\n\n"
        "## Contribution\n\nA novel contribution paragraph.\n\n"
        "## Method\n\n- step\n\n"
        "## Significance for convex\n\nWhy this matters paragraph.\n\n"
        "## Tags\n\nconvex, optimization\n",
        encoding="utf-8",
    )
    (iso / "output" / "bibliography" / "references_deep.bib").write_text(
        "@article{alice2020convexity,\n"
        "  title={On Convexity},\n"
        "  author={Alice and Bob},\n"
        "  year={2020},\n"
        "  doi={10.1/x}\n"
        "}\n",
        encoding="utf-8",
    )
    _seal(iso)
    return iso


def test_skips_when_no_deep_search(tmp_path: Path, capsys):
    iso = tmp_path / "empty"
    iso.mkdir()
    config = _make_config()
    exit_code = compose_literature_review(iso, config)
    assert exit_code == 2


def test_writes_section_with_all_keys(tmp_path: Path):
    iso = _setup_iso_with_deep_search(tmp_path)
    config = _make_config()
    exit_code = compose_literature_review(iso, config)
    assert exit_code == 0

    out_md = iso / "output" / "manuscript" / "S02_generated_literature_review.md"
    assert out_md.exists()
    text = out_md.read_text(encoding="utf-8")
    assert "[@alice2020convexity]" in text
    assert "On Convexity" in text
    assert "DOI `10.1/x` ([open](https://doi.org/10.1/x))" in text
    assert "novel contribution paragraph" in text
    assert "Why this matters paragraph" in text
    assert "Supplemental S2" in text
    assert "\\newpage" in text
    assert "keyword from local)" in text

    summary_path = iso / "output" / "deep_search" / "composition_summary.json"
    assert summary_path.exists()
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    assert summary["unique_papers"] == 1
    assert summary["per_paper_notes_integrated"] == 1
    assert summary["missing_citation_keys"] == []
    assert summary["retrieval_sources"] == ["local"]


def test_colliding_keywords_keep_distinct_sources_tables_and_notes(tmp_path: Path):
    from template_search_project.publish.deep_custody import begin_deep_producer, finish_deep_producer

    config = _make_config()
    config.deep_search.keywords = ["convex", "Convex!"]
    deep = tmp_path / config.deep_search.output_dir
    first = deep / "convex"
    second = deep / "convex_2"
    (first / "per_paper").mkdir(parents=True)
    (second / "per_paper").mkdir(parents=True)
    a = {"id": "a:b", "title": "On Convexity", "year": 2020}
    b = {"id": "a/b", "title": "Second result", "year": 2021}
    moved = {"id": "moved", "title": "Moved result", "year": 2022}
    aggregate = {
        "keywords": config.deep_search.keywords,
        "unique_papers": [a, b, moved],
        "citation_keys": {"a:b": "first2020", "a/b": "second2021", "moved": "moved2022"},
    }
    (deep / "aggregate.json").write_text(json.dumps(aggregate), encoding="utf-8")
    (first / "papers.json").write_text(
        json.dumps({"keyword": "convex", "papers": [a], "per_source_counts": {"local": 1}}),
        encoding="utf-8",
    )
    (second / "papers.json").write_text(
        json.dumps({"keyword": "Convex!", "papers": [b, moved], "per_source_counts": {"crossref": 2}}),
        encoding="utf-8",
    )
    # Both IDs become a_b.md. The old moved.md is also covered by the current receipt.
    for directory, filename, contribution in [
        (first, "a_b.md", "First note."),
        (second, "a_b.md", "Second note."),
        (first, "moved.md", "Stale note."),
        (second, "moved.md", "Current note."),
    ]:
        (directory / "per_paper" / filename).write_text(f"## Contribution\n\n{contribution}\n", encoding="utf-8")
    bib = tmp_path / config.deep_search.unified_bibtex_path
    bib.parent.mkdir(parents=True)
    bib.write_text(
        "@article{first2020, title={On Convexity}, year={2020}}\n"
        "@article{second2021, title={Second result}, year={2021}}\n"
        "@article{moved2022, title={Moved result}, year={2022}}\n",
        encoding="utf-8",
    )
    finish_deep_producer(tmp_path, config.deep_search, begin_deep_producer(config.deep_search), deep)

    assert compose_literature_review(tmp_path, config) == 0
    text = (tmp_path / "output/manuscript/S02_generated_literature_review.md").read_text(encoding="utf-8")
    first_table, rest = text.split("## Convex!\n")
    second_table, notes = rest.split("## Per-paper synthesis")
    assert "| [@first2020] | On Convexity |" in first_table and "local=1" in first_table
    assert "Second result" not in first_table and "Moved result" not in first_table
    assert "| [@second2021] | Second result |" in second_table and "crossref=2" in second_table
    assert "| [@moved2022] | Moved result |" in second_table and "On Convexity" not in second_table
    assert notes.split("---", 1)[0].strip().split("\n\n") == [
        "### [@first2020] — On Convexity",
        "**Contribution.** First note.",
        "### [@second2021] — Second result",
        "**Contribution.** Second note.",
        "### [@moved2022] — Moved result",
        "**Contribution.** Current note.",
    ]
    assert "Stale note." not in text
    summary = json.loads((deep / "composition_summary.json").read_text(encoding="utf-8"))
    assert summary["retrieval_sources"] == ["crossref", "local"]
    assert summary["per_paper_notes_integrated"] == 3


@pytest.mark.parametrize("problem", ["missing", "mismatch", "invalid", "ambiguous"])
def test_refuses_unattributable_keyword_notes(tmp_path: Path, capsys, problem: str):
    iso = _setup_iso_with_deep_search(tmp_path)
    deep = iso / "output/deep_search"
    path = deep / "convex/papers.json"
    record = json.loads(path.read_text(encoding="utf-8"))
    if problem == "missing":
        path.unlink()
        diagnostic = "Missing convex/papers.json"
    else:
        if problem == "mismatch":
            record["keyword"] = "other"
            diagnostic = "Keyword mismatch"
        elif problem == "invalid":
            record["papers"] = [{"id": " "}]
            diagnostic = "Invalid paper records"
        else:
            # This second ID would overwrite doi:10.1/x even if the merge dropped it.
            record["papers"].append({"id": "doi/10.1:x", "title": "Different result"})
            diagnostic = "Ambiguous per-paper note 'doi_10.1_x.md'"
        path.write_text(json.dumps(record), encoding="utf-8")
    _seal(iso)

    assert compose_literature_review(iso, _make_config()) == 1
    assert diagnostic in capsys.readouterr().err
    assert not (iso / "output/manuscript/S02_generated_literature_review.md").exists()
    assert not (deep / "composition_summary.json").exists()


def test_changed_bibliography_is_refused(tmp_path: Path):
    iso = _setup_iso_with_deep_search(tmp_path)
    (iso / "output" / "bibliography" / "references_deep.bib").write_text("% changed bib\n", encoding="utf-8")
    assert compose_literature_review(iso, _make_config()) == 1
    assert not (iso / "output" / "manuscript" / "S02_generated_literature_review.md").exists()


def test_custom_output_path(tmp_path: Path):
    iso = _setup_iso_with_deep_search(tmp_path)
    custom = iso / "manuscript" / "custom_lit_review.md"
    config = _make_config()
    exit_code = compose_literature_review(iso, config, str(custom))
    assert exit_code == 0
    assert custom.exists()
    assert "[@alice2020convexity]" in custom.read_text(encoding="utf-8")


def test_default_writes_generated_supplement(tmp_path: Path):
    """When output/manuscript/ already exists, the composed section is
    mirrored there too (defensive parity write)."""
    iso = _setup_iso_with_deep_search(tmp_path)
    (iso / "output" / "manuscript").mkdir(parents=True)
    config = _make_config()
    exit_code = compose_literature_review(iso, config)
    assert exit_code == 0
    mirrored = iso / "output" / "manuscript" / "S02_generated_literature_review.md"
    assert mirrored.exists()
    assert "[@alice2020convexity]" in mirrored.read_text(encoding="utf-8")


def test_no_per_paper_notes_adds_omission_note(tmp_path: Path):
    """When per-paper notes exist but carry no Contribution section, the
    section is skipped with an explanatory note instead of placeholders."""
    iso = tmp_path / "iso"
    iso.mkdir()
    (iso / "manuscript").mkdir()
    (iso / "output" / "bibliography").mkdir(parents=True)
    deep = iso / "output" / "deep_search"
    (deep / "convex" / "per_paper").mkdir(parents=True)
    aggregate = {
        "keywords": ["convex"],
        "unique_papers": [{"id": "doi:10.1/x", "title": "On Convexity", "year": 2020, "doi": "10.1/x"}],
        "citation_keys": {"doi:10.1/x": "alice2020convexity"},
    }
    (deep / "aggregate.json").write_text(json.dumps(aggregate), encoding="utf-8")
    (deep / "convex" / "papers.json").write_text(
        json.dumps(
            {
                "keyword": "convex",
                "papers": aggregate["unique_papers"],
                "per_source_counts": {},
                "errors": {},
            }
        ),
        encoding="utf-8",
    )
    # Note without a Contribution section.
    (deep / "convex" / "per_paper" / "doi_10.1_x.md").write_text("# Notes\n\n## Tags\n\nconvex\n", encoding="utf-8")
    (iso / "output" / "bibliography" / "references_deep.bib").write_text(
        "@article{alice2020convexity, title={On Convexity}, year={2020}}\n", encoding="utf-8"
    )
    _seal(iso)
    config = _make_config()
    exit_code = compose_literature_review(iso, config)
    assert exit_code == 0
    text = (iso / "output" / "manuscript" / "S02_generated_literature_review.md").read_text(encoding="utf-8")
    assert "Per-paper synthesis omitted" in text
    assert "sources were not declared in the replay artifacts" in text
    assert "from )" not in text
