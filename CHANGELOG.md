# Changelog

All notable changes to this project will be documented in this file.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

## [1.2.0] — 2026-12-09

### Changed
- Update to Scientific Colour Maps 9.0.0 and regenerate the packages and
  preview images, including the new `batlowO`, `delphi`, and `ston` packages.
- Publish an SCM release after its version change reaches `main`, with a
  manual workflow option for a missed release, and upgrade JavaScript actions
  to Node 24-based versions.
- Remove obsolete generated packages when regenerating for an upstream update
  or release, and include README preview images in release bundles.

## [1.1.0] — 2026-11-08

### Changed
- **Breaking**: loading a categorical colormap package no longer re-styles
  every plot in the document. The `every axis` cycle list, `bar cycle list`,
  `area cycle list`, and legend-style overrides are only applied when the
  package is loaded with the new `activate` option
  (`\usepackage[activate]{batlow}`); a plain load only defines the
  colormaps (and pins the eponymous one as default). Documents relying
  on the unconditional overrides must add the option — `test.tex` does.
  Verified programmatically: with `[activate]`, all `test.tex` pages are
  pixel-identical to before; a plain load renders pixel-identical to a
  document without any colormap package; legend swatches are filled
  rectangles with the option and outlined without it.
- **Breaking**: `arealegendstyle.sty` no longer overrides any styles when
  loaded. Its legend styles (now including the previously missing
  `bar legend`) are collected in the `scm legend styles` style, applied by
  the `[activate]` option of categorical packages or manually via
  `\pgfplotsset{scm legend styles}`.
- Legend styles are centralized in `arealegendstyle.sty` instead of being
  duplicated into every generated categorical package: the file now carries
  proper `\ProvidesPackage`/`\RequirePackage{pgfplots}` headers and the
  previously missing `bar legend` style, and the generator no longer emits
  `area legend`/`bar legend` overrides. Rendering is unchanged.
- The upstream-update workflow runs `make test-latex` in addition to the
  Python tests, so the automated update PR is gated on every generated
  package compiling, not only on the generator's output being well-formed.
- The upstream-update workflow queries Zenodo's InvenioRDM API through
  `scripts/detect_upstream_update.py` and `scripts/apply_upstream_update.py`
  (extracted from inline workflow code), derives the version-specific
  download URL and directory names, and installs `texlive-latex-extra`
  so `test.tex` can build with the `standalone` class.

### Fixed
- `.DS_Store` is no longer tracked (it was already listed in
  `.gitignore`).
- Generated packages end with `\pgfplotsset{colormap name=<name>}`, making
  the eponymous continuous colormap the deterministic document default.
  Previously, every `/pgfplots/colormap` definition silently activated
  itself, so the discrete variants (defined last) won: loading `batlow`
  made `batlow100` the default colormap, and the "Continuous Colormap"
  page of `test.tex` rendered the 100-sample variant (the continuous
  preview image changes accordingly).
- Format all colour values in generated `.sty` files as fixed-point decimals.
  Small values were previously emitted in scientific notation (e.g. `3e-05`),
  which xcolor cannot parse, so loading `bamako.sty` failed with
  `Missing = inserted for \ifnum`.
- Regression test asserting that generated files contain no scientific
  notation.
- Remove the documented `--include-cyclic` flag from the README;
  it never existed in `translate_colormaps.py`.
- The upstream-update flow no longer breaks on a major version bump:
  `.gitignore` now ignores the downloaded source tree and zip for any
  major version (previously only a single major version, so a bump could
  have committed ~80 MB of upstream source data to the automated update PR),
  and the test suite discovers the downloaded source directory by pattern
  instead of hardcoding a specific version. The Makefile's archive path and
  the generator's default source directory now derive from version metadata,
  while upstream updates refresh that metadata and the README citation.

### Added
- The cyclic/omnidirectional colormaps (`bamO`, `brocO`, `corkO`, `romaO`,
  `vikO`) are now generated, bringing the total to 40 packages. They are
  ordinary colormaps as far as PGFplots is concerned; the README documents
  their periodic semantics. Verified programmatically: rendered colours
  match the source data within a channel delta of 2, and the wrap-around
  (first and last colour nearly equal) is visible in the render.
- `make test-latex` compiles a generated `loadall.tex` document that loads
  every generated package, and CI builds it alongside `test.tex`, so
  load-time errors in any of the 40 `.sty` files are caught instead of
  only in `batlow`.

## [1.0.0] — 2026-04-12

### Added
- Initial tracked release.
- `translate_colormaps.py` generates 35 PGFplots `.sty` files from the
  upstream Scientific Colour Maps data.
- `arealegendstyle.sty` for enhanced PGFplots legend styling.
- `test.tex` demonstrating surface plots, discrete colormaps, line cycles,
  stacked area charts, and grouped bar charts.
- `LICENSE` (MIT) for the translation tooling.
- `requirements.txt` documenting the `numpy` dependency.
- `Makefile` with `download`, `generate`, and `test` targets.
- CLI arguments (`--input`, `--output`) for `translate_colormaps.py`.
- GitHub Actions CI: Python (pytest) and LaTeX (latexmk) jobs.

### Source data
- Scientific Colour Maps **8.0.1** by Fabio Crameri
  ([DOI 10.5281/zenodo.8409685](https://doi.org/10.5281/zenodo.8409685),
  released 2023-10-05).
- Cyclic/omnidirectional variants (`bamO`, `brocO`, `corkO`, `romaO`, `vikO`)
  are intentionally excluded from generation.
