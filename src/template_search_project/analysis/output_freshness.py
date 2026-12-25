"""Detect stale committed deterministic output artifacts.

The CI-safe core pipeline is deterministic given the committed corpus and
configuration. This module regenerates the deterministic subset in a temporary
project root and compares the bytes with the committed ``output/`` tree so a
stale publication snapshot cannot land on ``main``.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

#: Deterministic produced files that must match a fresh offline run.
DETERMINISTIC_FILES: tuple[str, ...] = (
    "output/bibliography/references.bib",
    "output/bibliography_projection.json",
    "output/corpus.json",
    "output/data/manuscript_variables.json",
    "output/figures/figure_registry.json",
    "output/reading_report.md",
    "output/run_summary.json",
    "output/search/results.json",
)

#: Generated images whose raster bytes depend on the platform's matplotlib and
#: freetype build; check presence rather than byte equality.
PLATFORM_DEPENDENT_FILES: tuple[str, ...] = (
    "output/figures/papers_per_source.png",
    "output/figures/score_distribution.png",
    "output/figures/year_histogram.png",
)

#: Deterministic produced directories that must match a fresh offline run.
DETERMINISTIC_DIRS: tuple[str, ...] = ("output/manuscript",)


@dataclass(frozen=True)
class OutputFreshnessResult:
    """Outcome of comparing committed output to a fresh offline run."""

    drifted: list[str] = field(default_factory=list)
    checked: list[str] = field(default_factory=list)

    @property
    def fresh(self) -> bool:
        """Whether every compared deterministic artifact matches."""
        return not self.drifted


def _artifact_files(root: Path) -> set[str]:
    files: set[str] = set()
    for relative in (*DETERMINISTIC_FILES, *PLATFORM_DEPENDENT_FILES):
        if (root / relative).is_file():
            files.add(relative)
    for directory in DETERMINISTIC_DIRS:
        base = root / directory
        if base.is_dir():
            for path in base.rglob("*"):
                if path.is_file():
                    files.add(path.relative_to(root).as_posix())
    return files


def compare_output_trees(committed: Path, fresh: Path) -> OutputFreshnessResult:
    """Compare deterministic artifacts between two project roots."""
    committed_files = _artifact_files(committed)
    fresh_files = _artifact_files(fresh)
    drifted: list[str] = []
    checked = sorted(committed_files | fresh_files)
    for relative in checked:
        left = committed / relative
        right = fresh / relative
        if not left.is_file() or not right.is_file():
            drifted.append(relative)
        elif relative in PLATFORM_DEPENDENT_FILES:
            # Raster bytes are platform-dependent; presence is sufficient.
            continue
        elif left.read_bytes() != right.read_bytes():
            drifted.append(relative)
    return OutputFreshnessResult(drifted=drifted, checked=checked)


def _run_producer(script: Path, project_root: Path, extra_args: list[str], timeout: float) -> None:
    command = [sys.executable, str(script), "--project-root", str(project_root), *extra_args]
    completed = subprocess.run(
        command,
        check=False,
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout).strip()
        raise RuntimeError(f"{script.name} failed with exit code {completed.returncode}: {detail}")


def check_output_freshness(project_root: Path, *, timeout: float = 300.0) -> OutputFreshnessResult:
    """Regenerate deterministic outputs in a temp root and compare with committed."""
    root = Path(project_root).resolve()
    temp_root = Path(tempfile.gettempdir()).resolve()
    with tempfile.TemporaryDirectory(prefix="output-freshness-", dir=temp_root) as temp_dir:
        fresh = Path(temp_dir)
        shutil.copytree(root / "docs" / "manuscript", fresh / "docs" / "manuscript")
        shutil.copytree(root / "data", fresh / "data")
        _run_producer(root / "scripts" / "run_search_pipeline.py", fresh, ["--no-llm"], timeout)
        _run_producer(root / "scripts" / "y_generate_search_figures.py", fresh, [], timeout)
        _run_producer(root / "scripts" / "z_generate_manuscript_variables.py", fresh, [], timeout)
        return compare_output_trees(root, fresh)


__all__ = [
    "DETERMINISTIC_DIRS",
    "DETERMINISTIC_FILES",
    "PLATFORM_DEPENDENT_FILES",
    "OutputFreshnessResult",
    "check_output_freshness",
    "compare_output_trees",
]
