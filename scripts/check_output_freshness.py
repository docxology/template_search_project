#!/usr/bin/env python3
"""Check that committed deterministic output artifacts match a fresh offline run."""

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

from template_search_project.analysis.output_freshness import check_output_freshness  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--project-root",
        default=str(_project_root),
        help="Project root for deterministic output paths (defaults to this script's project).",
    )
    args = parser.parse_args(argv)

    result = check_output_freshness(Path(args.project_root))
    if result.drifted:
        print("Stale committed output artifact(s):", file=sys.stderr)
        for relative in result.drifted:
            print(f"  - {relative}", file=sys.stderr)
        return 1

    print(f"Committed output matches a fresh offline run ({len(result.checked)} artifacts).")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
