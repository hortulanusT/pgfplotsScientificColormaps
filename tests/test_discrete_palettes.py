from pathlib import Path
import re
import shutil
import subprocess
import sys

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import translate_colormaps


@pytest.mark.parametrize(
    "sizes",
    [("10", "25", "50", "100"), ("5", "10", "15", "25"), (), None],
)
def test_generated_discrete_variants_follow_source_files(tmp_path, sizes):
    source = tmp_path / "source"
    colourmap = source / "testmap"
    discrete = colourmap / "DiscretePalettes"
    colourmap.mkdir(parents=True)
    (colourmap / "testmap.txt").write_text("0 0 0\n1 1 1\n", encoding="utf-8")
    if sizes is not None:
        discrete.mkdir()
        for size in sizes:
            (discrete / f"testmap{size}.txt").touch()
        (discrete / "other15.txt").touch()
        (discrete / "testmap-not-a-size.txt").touch()
        (discrete / "testmap999.txt").mkdir()

    output = tmp_path / "output"
    translate_colormaps.generate_styles(source, output)
    content = (output / "testmap.sty").read_text(encoding="utf-8")

    assert re.findall(r"/pgfplots/colormap = \{testmap(\d+)\}", content) == list(sizes or ())
    for size in sizes or ():
        assert f"samples of colormap = {{{size} of testmap, sample for=const}}" in content
    assert ("samples of colormap" in content) == bool(sizes)


@pytest.mark.skipif(shutil.which("latexmk") is None, reason="latexmk is not installed")
def test_preview_builds_without_upstream_discrete_palettes(tmp_path):
    colourmap = tmp_path / "source" / "batlow"
    categorical = colourmap / "CategoricalPalettes"
    categorical.mkdir(parents=True)
    colours = "0 0 0\n0.25 0.25 0.25\n0.5 0.5 0.5\n0.75 0.75 0.75\n1 1 1\n"
    (colourmap / "batlow.txt").write_text(colours, encoding="utf-8")
    (categorical / "batlowS.txt").write_text(colours, encoding="utf-8")
    translate_colormaps.generate_styles(tmp_path / "source", tmp_path / "ScientificColourMapsTikz")
    for filename in ("test.tex", "arealegendstyle.sty"):
        shutil.copy(REPO_ROOT / filename, tmp_path / filename)

    result = subprocess.run(
        ["latexmk", "-pdf", "-interaction=nonstopmode", "-halt-on-error", "test.tex"],
        cwd=tmp_path, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
    )
    assert result.returncode == 0, result.stdout
