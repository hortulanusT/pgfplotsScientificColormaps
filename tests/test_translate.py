from pathlib import Path
import re
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import translate_colormaps


def source_dir():
    """Locate the downloaded Scientific Colour Maps source directory.

    The directory name carries the upstream major version
    (ScientificColourMaps8, ScientificColourMaps9, ...), so it is
    discovered by pattern instead of a hardcoded name; otherwise the
    tests would break whenever the upstream-update automation moves to
    a new major version.
    """
    candidates = [
        path for path in REPO_ROOT.glob("ScientificColourMaps[0-9]*")
        if path.is_dir()
    ]
    if not candidates:
        raise FileNotFoundError(
            f"No ScientificColourMaps<N> source directory found in {REPO_ROOT}; "
            "run 'make download' first"
        )
    return max(candidates, key=lambda p: int(re.search(r"\d+$", p.name).group()))


SOURCE_DIR = source_dir()


def selected_source_directories():
    source_root = translate_colormaps.resolve_source_root(SOURCE_DIR)
    return [
        path for path in sorted(source_root.iterdir(), key=lambda path: path.name)
        if translate_colormaps.should_generate(path)
    ]


def discrete_variants_for(colourmap_dir):
    discrete_dir = colourmap_dir / "DiscretePalettes"
    if not discrete_dir.exists():
        return []

    pattern = re.compile(rf"^{re.escape(colourmap_dir.name)}(\d+)\.txt$")
    variants = []

    for path in sorted(discrete_dir.glob("*.txt")):
        match = pattern.match(path.name)
        if match:
            variants.append(match.group(1))

    return variants


def test_generated_styles_handle_archive_with_wrapped_source_directory(tmp_path):
    source_root = tmp_path / "ScientificColourMaps9"
    colourmap_dir = source_root / "ScientificColourMaps9" / "testmap"
    colourmap_dir.mkdir(parents=True)
    (colourmap_dir / "testmap.txt").write_text(
        "0.0 0.0 0.0\n1.0 1.0 1.0\n",
        encoding="utf-8",
    )

    output_dir = tmp_path / "generated"
    translate_colormaps.generate_styles(source_root, output_dir)

    generated_style = output_dir / "testmap.sty"
    assert generated_style.exists()
    assert "\\ProvidesPackage{testmap}" in generated_style.read_text(encoding="utf-8")


def test_generated_file_set_matches_selected_source_directories(tmp_path):
    translate_colormaps.generate_styles(SOURCE_DIR, tmp_path)

    source_root = translate_colormaps.resolve_source_root(SOURCE_DIR)
    expected = {path.name for path in selected_source_directories()}
    generated = {path.stem for path in tmp_path.glob("*.sty")}

    assert generated == expected

    for source_path in source_root.iterdir():
        if source_path.is_dir() and not translate_colormaps.should_generate(source_path):
            assert not (tmp_path / f"{source_path.name}.sty").exists()


def test_generated_styles_match_discrete_variants_in_source(tmp_path):
    translate_colormaps.generate_styles(SOURCE_DIR, tmp_path)

    for colourmap_dir in selected_source_directories():
        colourmap = colourmap_dir.name
        style_file = tmp_path / f"{colourmap}.sty"
        content = style_file.read_text(encoding="utf-8")

        assert style_file.stat().st_size > 0
        assert (
            f"% Generated from Scientific Colour Maps "
            f"{translate_colormaps.SCIENTIFIC_COLOUR_MAPS_VERSION} "
            f"(https://doi.org/{translate_colormaps.SCIENTIFIC_COLOUR_MAPS_VERSION_DOI})"
        ) in content
        assert (
            f"% Parent DOI: https://doi.org/"
            f"{translate_colormaps.SCIENTIFIC_COLOUR_MAPS_PARENT_DOI}"
        ) in content
        assert (
            f"\\ProvidesPackage{{{colourmap}}}"
            f"[{translate_colormaps.SCIENTIFIC_COLOUR_MAPS_DATE} "
            f"Scientific Colour Maps {translate_colormaps.SCIENTIFIC_COLOUR_MAPS_VERSION}]"
        ) in content
        assert "\\RequirePackage{xcolor}" in content
        assert "\\RequirePackage{pgfplots}" in content
        assert f"/pgfplots/colormap = {{{colourmap}}}" in content

        variants = discrete_variants_for(colourmap_dir)
        if variants:
            assert "samples of colormap" in content
            for variant in variants:
                assert f"/pgfplots/colormap = {{{colourmap}{variant}}}" in content
                assert f"samples of colormap = {{{variant} of {colourmap}, sample for=const}}" in content
        else:
            assert "samples of colormap" not in content


def test_generated_styles_match_categorical_variants_in_source(tmp_path):
    translate_colormaps.generate_styles(SOURCE_DIR, tmp_path)

    for colourmap_dir in selected_source_directories():
        colourmap = colourmap_dir.name
        content = (tmp_path / f"{colourmap}.sty").read_text(encoding="utf-8")
        categorical_source = colourmap_dir / "CategoricalPalettes" / f"{colourmap}S.txt"

        if categorical_source.exists():
            assert f"\\definecolorset{{rgb}}{{{colourmap}}}" in content
            assert f"\\pgfplotscreateplotcyclelist{{{colourmap}}}" in content
            assert f"\\pgfplotscreateplotcyclelist{{{colourmap} fill}}" in content
        else:
            assert "\\definecolorset" not in content
            assert "\\pgfplotscreateplotcyclelist" not in content


def test_generated_styles_do_not_ship_legend_styles(tmp_path):
    # Legend styles are centralized in arealegendstyle.sty; generated
    # packages must not duplicate them.
    translate_colormaps.generate_styles(SOURCE_DIR, tmp_path)

    for style_file in sorted(tmp_path.glob("*.sty")):
        content = style_file.read_text(encoding="utf-8")
        assert "area legend" not in content, (
            f"{style_file.name} ships an area legend override; "
            "legend styles belong in arealegendstyle.sty"
        )
        assert "bar legend" not in content, (
            f"{style_file.name} ships a bar legend override; "
            "legend styles belong in arealegendstyle.sty"
        )


def test_categorical_styles_gate_global_activation_behind_option(tmp_path):
    # Loading a categorical package must not re-style the whole document:
    # the global overrides live inside the [activate] option body.
    translate_colormaps.generate_styles(SOURCE_DIR, tmp_path)

    for colourmap_dir in selected_source_directories():
        colourmap = colourmap_dir.name
        content = (tmp_path / f"{colourmap}.sty").read_text(encoding="utf-8")
        has_categorical = (colourmap_dir / "CategoricalPalettes").exists()

        if has_categorical:
            assert "\\RequirePackage{arealegendstyle}" in content
            assert "\\DeclareOption{activate}" in content
            assert "\\ProcessOptions\\relax" in content
            activate_body = content[content.index("\\DeclareOption{activate}"):]
            assert "scm legend styles" in activate_body
            assert f"cycle list name = {colourmap}" in activate_body
            # nothing global may be applied outside the option body
            before_option = content[: content.index("\\DeclareOption{activate}")]
            assert "every axis" not in before_option
            assert "cycle list name" not in before_option
            assert "scm legend styles" not in before_option
        else:
            assert "\\DeclareOption" not in content
            assert "\\ProcessOptions" not in content
            assert "arealegendstyle" not in content


def test_arealegendstyle_is_central_home_of_legend_styles():
    content = (REPO_ROOT / "arealegendstyle.sty").read_text(encoding="utf-8")

    assert "\\ProvidesPackage{arealegendstyle}" in content
    assert "\\RequirePackage{pgfplots}" in content
    # the styles bundle applied by the [activate] option
    assert "/pgfplots/scm legend styles/.style" in content
    # the two styles the generated categorical packages rely on
    assert "area legend/.style" in content
    assert "bar legend/.style" in content


def test_generated_styles_pin_eponymous_colormap_as_default(tmp_path):
    # Every /pgfplots/colormap definition activates itself as the
    # document default, so without an explicit pin the last defined
    # variant (a discrete one) silently became the default colormap.
    translate_colormaps.generate_styles(SOURCE_DIR, tmp_path)

    for colourmap_dir in selected_source_directories():
        colourmap = colourmap_dir.name
        content = (tmp_path / f"{colourmap}.sty").read_text(encoding="utf-8")
        pin = f"\\pgfplotsset{{colormap name={colourmap}}}"
        assert content.count(pin) == 1, (
            f"{colourmap}.sty must pin its eponymous colormap as default exactly once"
        )
        # the pin must come after every colormap definition it overrides
        last_definition = content.rfind("/pgfplots/colormap = ")
        assert content.find(pin) > last_definition


def test_cyclic_variants_are_generated(tmp_path):
    # The cyclic/omnidirectional "O" variants are ordinary colormaps and
    # must not be excluded from generation.
    translate_colormaps.generate_styles(SOURCE_DIR, tmp_path)

    for name in ("bamO", "brocO", "corkO", "romaO", "vikO"):
        style_file = tmp_path / f"{name}.sty"
        assert style_file.exists(), f"{name}.sty is not generated"
        content = style_file.read_text(encoding="utf-8")
        assert f"/pgfplots/colormap = {{{name}}}" in content
        assert f"\\pgfplotsset{{colormap name={name}}}" in content


SCIENTIFIC_NOTATION = re.compile(r"\d[eE][-+]?\d")


def test_generated_styles_avoid_scientific_notation(tmp_path):
    # xcolor cannot parse scientific notation without a decimal point in the
    # mantissa (3e-05 fails, 3.0e-05 passes), so all emitted values must be
    # fixed-point decimals. This guards against regressions in the number
    # formatting of generated files.
    translate_colormaps.generate_styles(SOURCE_DIR, tmp_path)

    for style_file in sorted(tmp_path.glob("*.sty")):
        content = style_file.read_text(encoding="utf-8")
        match = SCIENTIFIC_NOTATION.search(content)
        assert match is None, (
            f"{style_file.name} contains scientific notation "
            f"({match.group(0)!r}), which xcolor cannot parse; "
            "all colour values must be formatted as fixed-point decimals"
        )