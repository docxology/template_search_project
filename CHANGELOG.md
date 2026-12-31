# Changelog

All notable changes to `template_search_project` are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and
[Calendar Versioning](https://calver.org/) for development editions.

## [Unreleased]

## [2026.12.31] (planned)

### Changed

- Use CalVer for development builds and the intended manuscript version.
- Restore the citation and CodeMeta records from the published v0.1 tag.
  The archived software, its DOI, the platform dependency and the bundled
  search corpus remain unchanged.

### Fixed

- Match literature review notes to each keyword's actual paper IDs and reject
  ambiguous note filenames within a keyword. Keep colliding keyword directories
  separate and verify each keyword's coverage and the merged paper IDs in the dashboard.
- Show the configured review stages consistently and handle blank abstracts in both reading reports.
- Point the standalone skill's shared references to the template repository.

## [0.2.0] - 2026-12-26

### Added

- Adopted the docxology public-repository standard documentation surfaces: guides, API reference index, verification record, compliance profile, and manuscript metadata.
- Aligned package, citation, changelog, and manuscript metadata at version `0.2.0`.
