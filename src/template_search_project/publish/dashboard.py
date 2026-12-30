"""Build the interactive search-coverage dashboard payload and panels.

Extracted from ``scripts/zzz_build_dashboard.py`` (thin-orchestrator
refactor): the script now only wires up argparse and calls into these
functions, which own the corpus loading, filtering, payload computation,
and :class:`~infrastructure.reporting.interactive_dashboard.InteractiveDashboard`
assembly.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from infrastructure.core.files.secure_write import read_bytes_confined
from infrastructure.reporting.interactive_dashboard import (
    InteractiveDashboard,
    Invariant,
    Panel,
)
from infrastructure.search.literature import Paper, merge_papers

from template_search_project.search.deep_search import keyword_slugs
from template_search_project.search.search_invariants import InvariantResult, all_invariants


def _keyword_evidence(directory: Path, keywords: list[str]) -> tuple[dict[str, int], list[str]]:
    """Read only the requested keyword files and replay the producer's cross-keyword merge."""
    counts: dict[str, int] = {}
    papers: list[Paper] = []
    for keyword, slug in keyword_slugs(keywords):
        try:
            record = json.loads(read_bytes_confined(directory, directory / slug / "papers.json"))
            if not isinstance(record, dict) or record.get("keyword") != keyword:
                continue
            rows = record.get("papers")
            if not isinstance(rows, list) or any(
                not isinstance(row, dict) or not isinstance(row.get("id"), str) or not row["id"].strip()
                for row in rows
            ):
                continue
            group = [Paper.from_dict(row) for row in rows]
        except (OSError, ValueError, KeyError, TypeError):
            # An unreadable result is missing evidence, even with a configured floor of zero.
            continue
        counts[keyword] = len({paper.id for paper in group})
        papers.extend(group)
    return counts, [paper.id for paper in merge_papers(papers)]


def load_papers(args: argparse.Namespace) -> tuple[list[dict], dict | None]:
    """Load the corpus JSON at ``args.corpus`` (accepting either a bare
    list of paper dicts or a ``{"papers": [...]}`` wrapper), and load the
    deep-search aggregate JSON at ``args.aggregate`` when it exists and
    actually contains a ``unique_papers`` key. Derive keyword counts and union
    IDs from sibling results, ignoring any such claims in the input JSON.

    Returns ``(papers, aggregate)`` where ``aggregate`` is ``None`` when
    no valid aggregate file was found.
    """
    raw = json.loads(args.corpus.read_text())
    papers = raw["papers"] if isinstance(raw, dict) and "papers" in raw else raw
    aggregate = None
    if args.aggregate is not None and args.aggregate.exists():
        agg = json.loads(args.aggregate.read_text())
        if isinstance(agg, dict) and "unique_papers" in agg:
            keywords = agg.get("keywords")
            if not isinstance(keywords, list) or not all(isinstance(k, str) for k in keywords):
                keywords = []
            agg["keyword_counts"], agg["keyword_union_ids"] = _keyword_evidence(
                args.aggregate.absolute().parent, keywords
            )
            aggregate = agg
    return papers, aggregate


def filter_papers(papers: list[dict], args: argparse.Namespace) -> list[dict]:
    """Drop papers outside the ``[args.year_min, args.year_max]`` range.

    Papers with a missing or non-numeric ``year`` are always kept (the
    filter only excludes papers it can positively confirm are out of
    range).
    """
    out = []
    for p in papers:
        y = p.get("year")
        if y is not None and isinstance(y, (int, float)):
            if args.year_min is not None and y < args.year_min:
                continue
            if args.year_max is not None and y > args.year_max:
                continue
        out.append(p)
    return out


def compute_payload(
    papers: list[dict],
    aggregate: dict | None,
) -> dict:
    """Compute the dashboard's JSON payload from *papers* (and, when
    available, the deep-search *aggregate*): per-year/source/venue-type
    counts, DOI/abstract/year coverage fractions, keyword list, and a
    20-paper preview slice. This is a pure function — no I/O — so it can
    be unit tested directly against small fixture corpora.
    """
    n = len(papers) or 1
    by_year: Counter[int] = Counter()
    by_source: Counter[str] = Counter()
    by_venue_type: Counter[str] = Counter()
    for p in papers:
        if isinstance(p.get("year"), (int, float)):
            by_year[int(p["year"])] += 1
        src = p.get("source") or p.get("backend") or "unknown"
        by_source[str(src)] += 1
        vt = p.get("venue_type") or "unknown"
        by_venue_type[str(vt)] += 1

    n_doi = sum(1 for p in papers if p.get("doi"))
    n_abstract = sum(1 for p in papers if isinstance(p.get("abstract"), str) and p["abstract"].strip())
    n_year = sum(1 for p in papers if isinstance(p.get("year"), (int, float)) and p["year"])

    keyword_overlap: list[list[int | str]] = []
    keywords: list[str] = []
    if aggregate is not None:
        raw_keywords = aggregate.get("keywords")
        if isinstance(raw_keywords, list):
            keywords = [str(keyword) for keyword in raw_keywords]

    return {
        "n_total": len(papers),
        "year_distribution": {str(k): v for k, v in sorted(by_year.items())},
        "source_distribution": dict(by_source),
        "venue_type_distribution": dict(by_venue_type),
        "coverage": {
            "doi": n_doi / n,
            "abstract": n_abstract / n,
            "year": n_year / n,
        },
        "keywords": keywords,
        "keyword_overlap_matrix": keyword_overlap,
        "papers_preview": [
            {
                "id": str(p.get("id", "")),
                "title": str(p.get("title", ""))[:120],
                "year": p.get("year"),
                "doi": p.get("doi"),
                "venue": p.get("venue"),
            }
            for p in papers[:20]
        ],
    }


def _to_dashboard_invariant(r: InvariantResult) -> Invariant:
    return Invariant(
        name=r.name,
        actual=r.actual,
        expected=r.expected,
        tol=r.tol,
        kind=r.kind,
        description=r.description,
    )


def build_dashboard(
    args: argparse.Namespace,
    payload: dict,
    papers: list[dict],
    aggregate: dict | None,
    *,
    repo_root: Path,
) -> InteractiveDashboard:
    """Assemble the :class:`InteractiveDashboard` for this run: title,
    hyperparameter panel (echoing the CLI args that produced *payload*),
    the raw payload, and one panel per coverage dimension (year, source,
    venue-type, DOI/abstract/year coverage, and the search-invariant
    results computed from *papers* + *aggregate*).
    """
    d = InteractiveDashboard(
        title="Literature Search Coverage Dashboard",
        subtitle=(
            f"{payload['n_total']} papers · "
            f"{len(payload['year_distribution'])} years · "
            f"{len(payload['source_distribution'])} sources · "
            "every floor and filter is CLI-configurable."
        ),
        project_name="template_search_project",
        repo_root=repo_root,
    )

    def _portable(path: Path | None) -> str | None:
        if path is None:
            return None
        text = str(path.resolve())
        root = str(repo_root.resolve())
        return text.replace(root, "<repo-root>") if text.startswith(root) else text

    d.set_hyperparameters(
        {
            # Paths use the `<repo-root>` placeholder so the self-contained
            # dashboard HTML stays clone-independent (never machine-local).
            "corpus_path": _portable(args.corpus),
            "aggregate_path": _portable(args.aggregate) if aggregate is not None else None,
            "year_min_filter": args.year_min,
            "year_max_filter": args.year_max,
            "doi_floor": args.doi_floor,
            "abstract_floor": args.abstract_floor,
            "year_floor": args.year_floor,
            "min_per_keyword": args.min_per_keyword,
            "n_papers": payload["n_total"],
            "n_keywords": len(payload["keywords"]),
        }
    )
    d.set_payload(payload)
    d.add_note(
        "Coverage floors are CLI-overridable and reflected in the "
        "invariants gate (default: 50% DOI / abstract, 70% year)."
    )

    # Year distribution
    yd = payload["year_distribution"]
    d.add_panel(
        Panel(
            panel_id="year_distribution",
            title="Papers per year",
            description="Distribution of publication years across the corpus.",
            traces=[
                {
                    "type": "bar",
                    "x": list(yd.keys()),
                    "y": list(yd.values()),
                    "marker": {"color": "#38bdf8"},
                },
            ],
            layout={"xaxis": {"title": "year"}, "yaxis": {"title": "count"}},
        )
    )

    # Source distribution
    sd = payload["source_distribution"]
    d.add_panel(
        Panel(
            panel_id="source_distribution",
            title="Papers per source backend",
            description="arXiv / Crossref / local / OpenAlex breakdown.",
            traces=[
                {
                    "type": "bar",
                    "x": list(sd.keys()),
                    "y": list(sd.values()),
                    "marker": {"color": "#a78bfa"},
                }
            ],
            layout={"xaxis": {"title": "source"}, "yaxis": {"title": "count"}},
        )
    )

    # Venue type breakdown
    vd = payload["venue_type_distribution"]
    d.add_panel(
        Panel(
            panel_id="venue_type",
            title="Venue-type breakdown",
            description="Conference / journal / book / preprint distribution.",
            traces=[
                {
                    "type": "pie",
                    "labels": list(vd.keys()),
                    "values": list(vd.values()),
                    "marker": {"colors": ["#22c55e", "#fb923c", "#a78bfa", "#94a3b8", "#f5f5f5"]},
                }
            ],
            layout={},
        )
    )

    # Coverage gauge
    cov = payload["coverage"]
    d.add_panel(
        Panel(
            panel_id="coverage",
            title="Metadata coverage",
            description=(
                f"DOI / abstract / year coverage; floors at "
                f"{args.doi_floor:.0%} / {args.abstract_floor:.0%} / "
                f"{args.year_floor:.0%}."
            ),
            traces=[
                {
                    "type": "bar",
                    "x": ["DOI", "abstract", "year"],
                    "y": [cov["doi"], cov["abstract"], cov["year"]],
                    "marker": {"color": ["#22c55e", "#fb923c", "#38bdf8"]},
                    "name": "actual",
                },
                {
                    "type": "scatter",
                    "mode": "markers",
                    "name": "floor",
                    "x": ["DOI", "abstract", "year"],
                    "y": [args.doi_floor, args.abstract_floor, args.year_floor],
                    "marker": {"color": "#ef4444", "size": 12, "symbol": "diamond"},
                },
            ],
            layout={
                "yaxis": {"title": "fraction", "range": [0, 1.05]},
                "legend": {"orientation": "h", "y": -0.2},
            },
        )
    )

    if payload["keywords"] and aggregate is not None:
        counts = aggregate.get("keyword_counts", {})
        d.add_panel(
            Panel(
                panel_id="keywords",
                title="Search keywords",
                description="Distinct paper IDs per keyword. Gaps indicate missing or invalid keyword results.",
                traces=[
                    {
                        "type": "bar",
                        "x": payload["keywords"],
                        "y": [counts.get(keyword) for keyword in payload["keywords"]],
                        "marker": {"color": "#facc15"},
                        "name": "papers per keyword",
                    }
                ],
                layout={
                    "xaxis": {"title": "keyword", "tickangle": -25},
                    "yaxis": {"title": "papers"},
                },
            )
        )

    for r in all_invariants(
        papers,
        aggregate=aggregate,
        doi_floor=args.doi_floor,
        abstract_floor=args.abstract_floor,
        year_floor=args.year_floor,
        min_per_keyword=args.min_per_keyword,
    ):
        d.add_invariant(_to_dashboard_invariant(r))

    return d


__all__ = [
    "build_dashboard",
    "compute_payload",
    "filter_papers",
    "load_papers",
]
