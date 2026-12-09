# tikzScientificColormaps

PGFplots-compatible colormap packages generated from
[Fabio Crameri's Scientific Colour Maps](https://www.fabiocrameri.ch/colourmaps/).

All credit for the colour design belongs to Fabio Crameri.
This repository only provides the tooling to translate his data into LaTeX/TikZ format.

## Prerequisites

**Python** (≥ 3.8)
```
pip install -r requirements.txt   # installs numpy
```

**LaTeX**: a distribution that includes `pgfplots` and `xcolor`
(e.g. TeX Live, MiKTeX, MacTeX).

## Workflow

The full pipeline consists of four steps:

### 1. Download the upstream source data

```bash
make download
```

This fetches the upstream Scientific Colour Maps archive from Zenodo
and extracts it into the corresponding source directory. The archive URL and
directory name track the upstream version recorded by the update workflow.
The source data is intentionally **not** committed to this repository.

### 2. Generate the LaTeX style files

```bash
make generate
# or manually:
python translate_colormaps.py
```

This reads every colormap directory under the extracted source directory and
writes the corresponding `.sty` file into `ScientificColourMapsTikz/`.

### 3. Install the style files

Copy (or symlink) the generated `.sty` files and `arealegendstyle.sty` into
your local `texmf` tree:

```bash
cp ScientificColourMapsTikz/*.sty arealegendstyle.sty ~/texmf/tex/latex/colormaps/
```

### 4. Use in LaTeX

```latex
\usepackage[activate]{ScientificColourMapsTikz/batlow}   % during development
% or, after installing:
\usepackage[activate]{batlow}
```

Loading a package only defines its colormaps and makes the eponymous
colormap the document default. The optional `activate` flag — available
for the categorical maps — additionally opts in to the global styling
that used to be applied unconditionally:

- `every axis` uses the map's line cycle list,
- `bar cycle list` and `area cycle list` use its fill cycle list,
- `area legend` and `bar legend` render filled colour swatches
  (the style definitions live centrally in `arealegendstyle.sty` and
  can also be applied manually with `\pgfplotsset{scm legend styles}`).

Prefer local control? Load the package without the option and set
`cycle list name=batlow`, `area legend`, and friends on individual axes.

See `test.tex` for a full working example including surface plots, discrete
colormaps, line cycle lists, stacked area charts, and grouped bar charts. Its
discrete example samples the continuous map, so it does not depend on an
upstream discrete palette being available.

## Preview

The images below are generated from separate pages of `test.tex`, which serves
both as the example document and as the source for these README preview assets.

<p>
	<img src="docs/test-preview-continuous.png" alt="Continuous colormap example" width="19.5%" />
	<img src="docs/test-preview-discrete.png" alt="Discrete colormap example" width="19.5%" />
	<img src="docs/test-preview-line.png" alt="Line cycle list example" width="19.5%" />
	<img src="docs/test-preview-area.png" alt="Stacked area example" width="19.5%" />
	<img src="docs/test-preview-bar.png" alt="Grouped bar chart example" width="19.5%" />
</p>

## Available colormaps

| Type | Names |
|---|---|
| Sequential | acton, bamako, batlow, batlowK, batlowW, bilbao, buda, davos, devon, glasgow, grayC, hawaii, imola, lajolla, lapaz, lipari, navia, naviaW, nuuk, oslo, tokyo, turku |
| Diverging | bam, berlin, broc, cork, lisbon, managua, roma, tofino, vik |
| Multi-sequential | bukavu, fes, oleron, vanimo |
| Cyclic/omnidirectional | bamO, brocO, corkO, romaO, vikO |

Each colormap provides:
- **Continuous** variant: `batlow`
- **Discrete** variants (if available): sizes follow the upstream palette files,
  for example `batlow10`, `batlow25`, `batlow50`, `batlow100`
- **Categorical** cycle lists (if available): `\pgfplotscreateplotcyclelist{batlow}{…}`

> **Note on "O" variants** (`bamO`, `brocO`, `corkO`, `romaO`, `vikO`):
> These are cyclic/omnidirectional maps: both ends of the colormap
> represent the same class of data, so the colour scale wraps around —
> use them for periodic quantities such as phase or direction, where
> values just below the minimum and just above the maximum should get
> similar colours. PGFplots has no special notion of cyclic colormaps,
> so they are provided as ordinary colormaps; making the wrap-around
> meaningful (e.g. by scaling your data so the full period maps onto
> the colormap range) is up to you.

## Version

| Component | Version | Date |
|---|---|---|
| This repository | v1.1.0 | 2026-11-08 |
| Scientific Colour Maps | 9.0.0 | 2026-11-18 |
| Zenodo DOI | [10.5281/zenodo.24343380](https://doi.org/10.5281/zenodo.24343380) | |

Release bundles (generated `.sty` files and preview assets) are published on
[GitHub Releases](https://github.com/hortulanusT/pgfplotsScientificColormaps/releases).
Repository releases use tags in the format `vX.Y.Z` (for example `v1.1.0`);
tags in the format `scm-vX.Y.Z` are reserved for releases that track an
upstream Scientific Colour Maps version bump. Every release states which
Scientific Colour Maps version it was generated from.

### Creating releases

The **Update Upstream Scientific Colour Maps** workflow checks Zenodo weekly
and can also be run manually from the Actions tab. It opens a pull request
with regenerated packages when a new version is found. Review and merge that
PR into `main`: the **Release** workflow detects the version change, builds
and tests the bundle, and publishes it as `scm-v<upstream-version>`. Automatic
PR creation requires Actions to be allowed to create pull requests in the
repository settings. CI runs for PRs created with `GITHUB_TOKEN` require
approval; the update workflow also runs its own checks before opening the PR.
The merge into `main` must not use a workflow's `GITHUB_TOKEN`, since pushes
made with that token do not trigger the Release workflow.

To publish the already-merged Scientific Colour Maps 9.0.0 update, first
merge these workflow changes, then select **Actions → Release → Run workflow**
on `main`. This creates `scm-v9.0.0` and its release. The same manual action
can recover a missed SCM release; it refuses to reuse a tag pointing to a
different commit. Re-run a failed release workflow at its original commit if
the tag was already created.

For a repository-only release, push a `vX.Y.Z` tag at the desired commit; the
Release workflow builds and publishes that tag. An `scm-vX.Y.Z` tag must match
the upstream version recorded at that commit. Releases are published using the
workflow's `contents: write` permission.

## License

The translation tooling in this repository is released under the
[MIT License](LICENSE).

The Scientific Colour Maps data by Fabio Crameri are also MIT-licensed;
the upstream copyright and license notice is included in [LICENSE](LICENSE).
See [doi.org/10.5281/zenodo.1243862](https://doi.org/10.5281/zenodo.1243862)
for the upstream source.

Please cite Crameri's work when using these colormaps in publications:

> Crameri, F. (2026). Scientific colour maps (9.0.0). Zenodo.
> https://doi.org/10.5281/zenodo.24343380