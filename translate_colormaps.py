#! /usr/bin/python

import argparse
import itertools
import re
import numpy as np
from pathlib import Path

SCIENTIFIC_COLOUR_MAPS_VERSION = "9.0.0"
SCIENTIFIC_COLOUR_MAPS_DATE = "2026/11/18"
SCIENTIFIC_COLOUR_MAPS_VERSION_DOI = "10.5281/zenodo.24343380"
SCIENTIFIC_COLOUR_MAPS_PARENT_DOI = "10.5281/zenodo.1243862"
SCIENTIFIC_COLOUR_MAPS_SOURCE_DIR = (
    f"ScientificColourMaps{SCIENTIFIC_COLOUR_MAPS_VERSION.split('.')[0]}"
)

ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
ALPHABET = list(''.join(word) for word in
             itertools.chain.from_iterable(
                 itertools.product(ALPHABET, repeat=i)
                     for i in range(1, 3)))


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="Translate Scientific Colour Maps into PGFplots .sty files."
    )
    parser.add_argument(
        "--input",
        default=SCIENTIFIC_COLOUR_MAPS_SOURCE_DIR,
        metavar="DIR",
        help="Path to the extracted ScientificColourMaps directory "
             f"(default: {SCIENTIFIC_COLOUR_MAPS_SOURCE_DIR})",
    )
    parser.add_argument(
        "--output",
        default="ScientificColourMapsTikz",
        metavar="DIR",
        help="Directory to write the generated .sty files into "
             "(default: ScientificColourMapsTikz)",
    )
    return parser.parse_args(argv)


def should_generate(colourmap):
  return (
      colourmap.is_dir()
      and colourmap.stem[0] != "+"
  )


def format_rgb(row):
  # Values are written with six decimal places, matching the source data
  # precision. The default float repr would emit scientific notation for
  # small values (e.g. 3e-05), which xcolor cannot parse.
  return f"{row[0]:.6f},{row[1]:.6f},{row[2]:.6f}"


def resolve_source_root(org_path):
  nested_path = org_path / org_path.name
  return nested_path if nested_path.is_dir() else org_path


def generate_styles(org_path, tikz_path):
  org_path = resolve_source_root(org_path)
  tikz_path.mkdir(exist_ok=True)

  for colourmap in sorted(org_path.iterdir(), key=lambda path: path.name):
    # Skip metadata folders (names starting with "+"). The cyclic/
    # omnidirectional "O" variants (bamO, brocO, corkO, romaO, vikO)
    # are ordinary colormaps as far as PGFplots is concerned and flow
    # through the same pipeline; their periodic semantics are the
    # user's job and documented in the README.
    if not should_generate(colourmap):
      continue

    print(f"Processing {colourmap}...")

    tikz_sty = tikz_path.joinpath(colourmap.stem).with_suffix(".sty")

    with open(tikz_sty, "w") as f:
      f.write(
          f"% Generated from Scientific Colour Maps {SCIENTIFIC_COLOUR_MAPS_VERSION} "
          f"(https://doi.org/{SCIENTIFIC_COLOUR_MAPS_VERSION_DOI})\n"
      )
      f.write(f"% Parent DOI: https://doi.org/{SCIENTIFIC_COLOUR_MAPS_PARENT_DOI}\n")
      f.write(f"% All credit for creating the colormaps to Fabio Crameri\n")

      f.write(
          f"\\ProvidesPackage{{{tikz_sty.stem}}}"
          f"[{SCIENTIFIC_COLOUR_MAPS_DATE} Scientific Colour Maps {SCIENTIFIC_COLOUR_MAPS_VERSION}]\n\n"
      )

      has_categorical = colourmap.joinpath("CategoricalPalettes").exists()

      f.write(f"\\RequirePackage{{xcolor}}\n")
      f.write(f"\\RequirePackage{{pgfplots}}\n")
      if has_categorical:
        # central home of the legend styles applied by [activate]
        f.write(f"\\RequirePackage{{arealegendstyle}}\n")
      f.write(f"\n")

      cmap_data = np.loadtxt(colourmap.joinpath(f"{colourmap.stem}.txt"))

      f.write(f"\\pgfplotsset{{\n")
      f.write(f"  /pgfplots/colormap = {{{colourmap.stem}}}{{\n")
      for row in cmap_data:
        f.write(f"      rgb=({format_rgb(row)})\n")
      f.write(f"  }}\n")
      f.write(f"}}\n\n")

      discrete_dir = colourmap / "DiscretePalettes"
      discrete_pattern = re.compile(rf"{re.escape(colourmap.stem)}(\d+)\.txt")
      discrete_variants = []
      for path in discrete_dir.glob("*.txt"):
        match = discrete_pattern.fullmatch(path.name)
        if path.is_file() and match:
          discrete_variants.append(match.group(1))

      if discrete_variants:
        f.write(f"\\pgfplotsset{{\n")
        for discrete_num in sorted(discrete_variants, key=int):
          f.write(f"  /pgfplots/colormap = {{{colourmap.stem}{discrete_num}}}{{\n")
          f.write(f"    samples of colormap = {{{discrete_num} of {colourmap.stem}, sample for=const}}\n")
          f.write(f"  }},\n")
        f.write(f"}}\n\n")

      # Every /pgfplots/colormap definition activates itself as the
      # document default, so without an explicit pin the last defined
      # colormap (a discrete variant) would silently win. Re-assert the
      # eponymous continuous map so loading the package always makes
      # <name> the default colormap.
      f.write(f"\\pgfplotsset{{colormap name={colourmap.stem}}}\n\n")

      if has_categorical:
        categorie_colours = np.loadtxt(colourmap.joinpath("CategoricalPalettes", f"{colourmap.stem}S.txt"))
        
        f.write(f"\\definecolorset{{rgb}}{{{colourmap.stem}}}{{}}{{\n")
        for i_row, row in enumerate(categorie_colours[:-1]):
          f.write(f"  {ALPHABET[i_row]},{format_rgb(row)};\n")
        f.write(f"  {ALPHABET[len(categorie_colours)-1]},{format_rgb(categorie_colours[-1])}\n")
        f.write(f"  }}\n\n")

        f.write(f"\\pgfplotscreateplotcyclelist{{{colourmap.stem}}}{{\n")
        for i_row, row in enumerate(categorie_colours[:-1]):
          f.write(f"  {colourmap.stem} {ALPHABET[i_row]},\n")
        f.write(f"  {colourmap.stem} {ALPHABET[len(categorie_colours)-1]}\n")
        f.write(f"}}\n\n")

        f.write(f"\\pgfplotscreateplotcyclelist{{{colourmap.stem} fill}}{{\n")
        for i_row, row in enumerate(categorie_colours[:-1]):
          f.write(f"  {{draw=none, fill={colourmap.stem} {ALPHABET[i_row]}}},\n")
        f.write(f"  {{draw=none, fill={colourmap.stem} {ALPHABET[len(categorie_colours)-1]}}}\n")
        f.write(f"}}\n\n")

        # Loading a package must not silently re-style every plot in the
        # document, so the global overrides (axis cycle list, bar/area
        # cycle lists, legend styles) are only applied when the user opts
        # in via the [activate] package option. The legend styles
        # themselves live centrally in arealegendstyle.sty.
        f.write(f"\\DeclareOption{{activate}}{{\n")
        f.write(f"  \\pgfplotsset{{\n")
        f.write(f"    every axis/.append style = {{\n")
        f.write(f"      cycle list name = {colourmap.stem}\n")
        f.write(f"    }},\n")
        f.write(f"    bar cycle list/.style = {{\n")
        f.write(f"      cycle list name= {colourmap.stem} fill\n")
        f.write(f"    }},\n")
        f.write(f"    area cycle list/.style = {{\n")
        f.write(f"      cycle list name= {colourmap.stem} fill\n")
        f.write(f"    }},\n")
        f.write(f"    scm legend styles\n")
        f.write(f"  }}\n")
        f.write(f"}}\n")
        f.write(f"\\ProcessOptions\\relax\n")


def main(argv=None):
  args = parse_args(argv)
  generate_styles(Path(args.input), Path(args.output))


if __name__ == "__main__":
  main()
        