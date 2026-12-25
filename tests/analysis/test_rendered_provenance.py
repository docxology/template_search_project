"""Tests for the standalone rendered-provenance receipt."""

from __future__ import annotations

import json
from pathlib import Path

from template_search_project.analysis.rendered_provenance import (
    RECEIPT_RELATIVE_PATH,
    build_rendered_provenance,
    write_rendered_provenance,
)


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_build_rendered_provenance_records_standalone_paths(tmp_path: Path) -> None:
    _write(tmp_path / "docs" / "manuscript" / "01_intro.md", "source")
    _write(tmp_path / "output" / "manuscript" / "01_intro.md", "rendered")
    _write(tmp_path / "output" / "web" / "_combined_manuscript.md", "combined")
    _write(tmp_path / "output" / "reports" / "artifact_manifest.json", "{}")
    _write(tmp_path / "output" / "reports" / "validation_report.json", "{}")
    _write(tmp_path / "output" / "reports" / "manuscript_composition.json", "{}")
    _write(tmp_path / "scripts" / "run_search_pipeline.py", "# stub\n")
    _write(tmp_path / "src" / "template_search_project" / "x.py", "# stub\n")
    _write(tmp_path / "docs" / "manuscript" / "config.yaml", "paper: {}\n")
    _write(tmp_path / "pyproject.toml", "[project]\n")
    _write(tmp_path / "review_config.yaml", "review: {}\n")

    payload = build_rendered_provenance(tmp_path)
    assert payload["project"] == "template_search_project"
    assert payload["evidence_mode"] == "standalone-current-output"
    assert payload["consumed_manuscript"] == [
        {
            "rendered_path": "output/manuscript/01_intro.md",
            "rendered_sha256": payload["consumed_manuscript"][0]["rendered_sha256"],
            "source_path": "docs/manuscript/01_intro.md",
            "source_sha256": payload["consumed_manuscript"][0]["source_sha256"],
        }
    ]
    assert set(payload["evidence_files"]) == {
        "artifact_manifest",
        "validation_report",
        "composition_manifest",
        "combined_manuscript",
    }
    for evidence in payload["evidence_files"].values():
        assert (tmp_path / evidence["path"]).is_file()
    assert payload["fingerprints"]["source"]["file_count"] == 1
    assert payload["fingerprints"]["output"]["file_count"] >= 1


def test_write_rendered_provenance_writes_receipt(tmp_path: Path) -> None:
    _write(tmp_path / "docs" / "manuscript" / "01_intro.md", "source")
    _write(tmp_path / "output" / "manuscript" / "01_intro.md", "rendered")
    _write(tmp_path / "output" / "web" / "_combined_manuscript.md", "combined")

    target = write_rendered_provenance(tmp_path)
    assert target == tmp_path / RECEIPT_RELATIVE_PATH
    payload = json.loads(target.read_text(encoding="utf-8"))
    assert payload["consumed_manuscript"][0]["source_path"] == "docs/manuscript/01_intro.md"
    # Missing evidence reports are skipped rather than recorded as broken paths.
    assert "artifact_manifest" not in payload["evidence_files"]
