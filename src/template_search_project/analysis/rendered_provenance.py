"""Write the standalone rendered-provenance receipt for tracked output artifacts."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from infrastructure.core.files.secure_write import atomic_write_text_confined

SCHEMA_VERSION = "template-rendered-provenance-v2"
EVIDENCE_MODE = "standalone-current-output"
PROJECT_NAME = "template_search_project"
RECEIPT_RELATIVE_PATH = "output/reports/rendered_provenance.json"

_EVIDENCE_PATHS: tuple[tuple[str, str], ...] = (
    ("artifact_manifest", "output/reports/artifact_manifest.json"),
    ("validation_report", "output/reports/validation_report.json"),
    ("composition_manifest", "output/reports/manuscript_composition.json"),
    ("combined_manuscript", "output/web/_combined_manuscript.md"),
)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _rel_files(root: Path, patterns: tuple[str, ...]) -> list[Path]:
    files: dict[str, Path] = {}
    for pattern in patterns:
        for path in root.glob(pattern):
            if path.is_file():
                files[path.relative_to(root).as_posix()] = path
    return [files[key] for key in sorted(files)]


def _fingerprint(root: Path, patterns: tuple[str, ...], *, exclude: tuple[str, ...] = ()) -> dict[str, object]:
    excluded = set(exclude)
    files = [path for path in _rel_files(root, patterns) if path.relative_to(root).as_posix() not in excluded]
    digest = hashlib.sha256()
    for path in files:
        digest.update(path.relative_to(root).as_posix().encode("utf-8"))
        digest.update(b"\0")
        digest.update(_sha256(path).encode("ascii"))
        digest.update(b"\n")
    return {"file_count": len(files), "sha256": digest.hexdigest()}


def _evidence_file(root: Path, relative: str) -> dict[str, object]:
    path = root / relative
    return {"path": relative, "size_bytes": path.stat().st_size, "sha256": _sha256(path)}


def build_rendered_provenance(project_root: Path) -> dict[str, object]:
    """Compute a deterministic provenance receipt for the current output tree."""
    root = Path(project_root).resolve()
    manuscript_dir = root / "docs" / "manuscript"
    rendered_dir = root / "output" / "manuscript"
    consumed: list[dict[str, object]] = []
    for source in sorted(manuscript_dir.glob("*.md")):
        rendered = rendered_dir / source.name
        if not rendered.is_file():
            continue
        consumed.append(
            {
                "source_path": source.relative_to(root).as_posix(),
                "source_sha256": _sha256(source),
                "rendered_path": rendered.relative_to(root).as_posix(),
                "rendered_sha256": _sha256(rendered),
            }
        )

    evidence = {key: _evidence_file(root, relative) for key, relative in _EVIDENCE_PATHS if (root / relative).is_file()}
    return {
        "schema_version": SCHEMA_VERSION,
        "evidence_mode": EVIDENCE_MODE,
        "project": PROJECT_NAME,
        "fingerprints": {
            "stage": _fingerprint(root, ("scripts/*.py",)),
            "source": _fingerprint(root, ("src/**/*.py",)),
            "config": _fingerprint(root, ("docs/manuscript/config.yaml", "pyproject.toml", "review_config.yaml")),
            "output": _fingerprint(root, ("output/**/*",), exclude=(RECEIPT_RELATIVE_PATH,)),
        },
        "evidence_files": evidence,
        "consumed_manuscript": consumed,
    }


def write_rendered_provenance(project_root: Path) -> Path:
    """Write the receipt under ``output/reports/rendered_provenance.json``."""
    root = Path(project_root).resolve()
    target = root / RECEIPT_RELATIVE_PATH
    payload = build_rendered_provenance(root)
    atomic_write_text_confined(root, target, json.dumps(payload, indent=2, sort_keys=True) + "\n")
    return target


__all__ = [
    "EVIDENCE_MODE",
    "PROJECT_NAME",
    "RECEIPT_RELATIVE_PATH",
    "SCHEMA_VERSION",
    "build_rendered_provenance",
    "write_rendered_provenance",
]
