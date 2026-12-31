# Current HTML reader

Open [the combined reader](web/index.html) in a browser from a local checkout.
It covers the offline search fixture and the examples cited in the
[deep-search supplement](../manuscript/S01_literature_review.md). The
bibliography contains the cited entries from the [standard references](../manuscript/references.bib)
and the [supplemental references](../manuscript/references_deep.bib).
Consult the [archived keyword tables](../deep_search_snapshot.md) for the
full historical search results.

The published HTML snapshot remains in `output/web/index.html`. To make a
current PDF or rebuild this reader, follow the
[pinned offline build and reader checks](../rendering_pipeline.md#refresh-the-current-html-reader).

## Current records and archived files

The [combined Markdown](../../output/web/_combined_manuscript.md) and its
[composition record](../../output/reports/manuscript_composition.json)
belong to the current reader. The HTML under `output/web/`, the PDF under
`output/pdf/`, and the slide decks under `output/slides/` are historical.
Their bytes and the earlier combined Markdown and reports are preserved in
[the output tree at 84468447](https://github.com/docxology/template_search_project/tree/84468447bc061dc75ec7a154c18c3e173d706585/output).
The files named `test_results.*` and `output_statistics.*` under
`output/reports/` also belong to that earlier snapshot.

The [validation report](../../output/reports/validation_report.json) checks
the files shipped together in this checkout. The
[artifact inventory](../../output/reports/artifact_manifest.json) checks
the stable output files. For the archived
[Chrome sidecar](../../output/figures/mermaid_inline/inline_mermaid.puppeteer.json),
the [pinned SDK](https://github.com/docxology/template/blob/dcd575061f72389f4b8adebd3aa440ef375dc951/infrastructure/core/pipeline/artifacts/_manifest.py#L190-L221)
normalizes only `executablePath` to `<runner-chrome>` before hashing.
The stored file's raw SHA-256 is
`4129d405418ca30af4171830e4b1f89834befdda10e4af3e2953ef9a45cb2110`.
Its inventory digest is
`bddd7d66f5ddfc2086b5d9e4e05762a517b8d153c886c0fc692b926fd220a486`.

These checks establish which files ship together. Use the
[current reader](web/index.html) for the current manuscript and the archived
tree to reproduce the older file set.

### Refresh the records

Keep the disposable render from the [reader build](../rendering_pipeline.md#refresh-the-current-html-reader).
In a second checkout of the same pinned SDK, put a clean checkout of the
same Search revision under `projects/working/template_search_project`.
Set `CHECK_ROOT` to that second SDK root. Local cache files would change
the inventory, so leave the second Search checkout free of analysis runs.
Copy only the renderer’s combined Markdown and composition record into it.
Validate all formats present, including the retained slides, without running
the renderer there.

```sh
(
  set -eu
  rel=projects/working/template_search_project
  rendered="$TEMPLATE_ROOT/$rel"
  inventory="$CHECK_ROOT/$rel"
  test "$TEMPLATE_ROOT" != "$CHECK_ROOT"
  test "$(git -C "$CHECK_ROOT" rev-parse HEAD)" = dcd575061f72389f4b8adebd3aa440ef375dc951
  test "$(git -C "$inventory" rev-parse HEAD)" = "$(git -C "$rendered" rev-parse HEAD)"
  test -z "$(git -C "$inventory" status --porcelain --ignored --untracked-files=all)"
  export SOURCE_DATE_EPOCH="$(git -C "$inventory" log -1 --format=%ct)"
  export ENABLE_PDF=true ENABLE_HTML=true ENABLE_SLIDES=true UV_OFFLINE=1
  for file in output/web/_combined_manuscript.md output/reports/manuscript_composition.json
  do
    cp "$rendered/$file" "$inventory/$file"
  done
  cd "$CHECK_ROOT"
  export TEMPLATE_ROOT="$CHECK_ROOT" TEMPLATE_REPO_ROOT="$CHECK_ROOT" PYTHONPATH="$CHECK_ROOT"
  "$TEMPLATE_PYTHON" scripts/pipeline/stage_04_validate.py --project working/template_search_project
  cd "$inventory"
  "$SEARCH_PYTHON" scripts/record_rendered_provenance.py
  git diff --stat -- output
)
```

The SDK validates the selected project.
`record_rendered_provenance.py` records the standalone source and output
hashes in [the Search receipt](../../output/reports/rendered_provenance.json).
Review the diff before copying the current reports and combined Markdown
back. Keep the archived HTML, PDF and slide files unchanged.

The checked-in reports use `SOURCE_DATE_EPOCH=1798739756`. The example
uses the Search commit time, so another commit can change report
timestamps and the hashes recorded for those reports.
