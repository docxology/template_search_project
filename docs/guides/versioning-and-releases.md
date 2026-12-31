# Versioning and releases

The next development edition is `2026.12.31`. Keep the planned changelog
heading, package version, lockfile, `__version__`, and manuscript
`paper.version` and `publication.intended_version` aligned. New development
uses `YYYY.MM.DD` with an optional numeric suffix for another build that day.

## Published software

The [v0.1 tag](https://github.com/docxology/template_search_project/tree/v0.1)
identifies the [published edition](https://doi.org/10.5281/zenodo.21298895).
The [concept DOI](https://doi.org/10.5281/zenodo.21298894) identifies the
series. Keep `CITATION.cff`, `codemeta.json`, and `.zenodo.json` identical to
the tagged records while the next edition is pending. Cite the deposited
software and include the source commit for runs of development code.

The [0.2.0 notes](../releases/v0.2.0.md) record an earlier repository update.
The [standalone guide](../../STANDALONE.md) retains the intended version from
that export. Consult the [manuscript configuration](../manuscript/config.yaml)
and the [current publishing status](../../README.md) for this build.

## Verify a development update

1. Run the [offline pipeline](../quickstart.md) to regenerate the hydrated
   manuscript and check output freshness.
2. Compare the three publication records with `v0.1` and check the
   [verification guide](../verification.md).
3. Obtain maintainer authorization for a release. Use the Template publication
   workflow to refresh the release records and export inventories. Preserve
   existing tags and deposited identifiers.
