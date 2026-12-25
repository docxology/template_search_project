#!/usr/bin/env python3
"""Write the standalone rendered-provenance receipt for output artifacts."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_project_root = Path(__file__).resolve().parent.parent
_original_import_paths = sys.path[:]
try:
    sys.path.insert(0, str(_project_root / "scripts"))
    from _search_sdk_bootstrap import select_platform_sdk

    select_platform_sdk(_project_root)
finally:
    sys.path[:] = _original_import_paths
sys.path.insert(0, str(_project_root / "src"))

from template_search_project.analysis.rendered_provenance import write_rendered_provenance  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--project-root",
        default=str(_project_root),
        help="Project root containing docs/manuscript and output/ (default: this script's project).",
    )
    args = parser.parse_args(argv)

    target = write_rendered_provenance(Path(args.project_root))
    print(str(target))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
