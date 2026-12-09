import os
from pathlib import Path
import subprocess
import sys

import pytest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "prepare_release.py"


@pytest.fixture
def repository(tmp_path):
    def git(*args):
        return subprocess.run(
            ["git", "-C", str(tmp_path), *args],
            check=True, text=True, capture_output=True,
        ).stdout.strip()

    git("init", "-q")
    git("config", "user.name", "Release test")
    git("config", "user.email", "release-test@example.invalid")
    git("config", "commit.gpgsign", "false")
    metadata = tmp_path / "translate_colormaps.py"
    metadata.write_text('SCIENTIFIC_COLOUR_MAPS_VERSION = "8.0.1"\n')
    git("add", "translate_colormaps.py")
    git("commit", "-qm", "Old version\n\nCo-authored-by: copilot-swe-agent[bot] <198982749+Copilot@users.noreply.github.com>")
    old_commit = git("rev-parse", "HEAD")
    metadata.write_text('SCIENTIFIC_COLOUR_MAPS_VERSION = "9.0.0"\n')
    git("commit", "-qam", "New version\n\nCo-authored-by: copilot-swe-agent[bot] <198982749+Copilot@users.noreply.github.com>")
    return tmp_path, git, old_commit


def run_release(repository, **overrides):
    path, _, before = repository
    output = path / "output"
    env = {
        **os.environ,
        "EVENT_NAME": "push",
        "REF": "refs/heads/main",
        "REF_NAME": "main",
        "BEFORE": before,
        "GITHUB_OUTPUT": str(output),
        **overrides,
    }
    result = subprocess.run(
        [sys.executable, str(SCRIPT)], cwd=path, env=env, text=True, capture_output=True
    )
    return result, output.read_text() if output.exists() else ""


def test_main_version_change_and_unchanged_push(repository):
    result, output = run_release(repository)
    assert result.returncode == 0, result.stderr
    assert output == "publish=true\ntag=scm-v9.0.0\n"

    path, git, _ = repository
    (path / "output").unlink()
    result, output = run_release(repository, BEFORE=git("rev-parse", "HEAD"))
    assert result.returncode == 0, result.stderr
    assert output == "publish=false\n"


def test_manual_release_requires_main(repository):
    result, output = run_release(repository, EVENT_NAME="workflow_dispatch")
    assert result.returncode == 0, result.stderr
    assert output == "publish=true\ntag=scm-v9.0.0\n"

    result, _ = run_release(repository, EVENT_NAME="workflow_dispatch", REF="refs/heads/feature")
    assert result.returncode != 0
    assert "main" in result.stderr


def test_tag_release_and_mismatched_scm_tag(repository):
    result, output = run_release(
        repository, REF="refs/tags/v1.2.0", REF_NAME="v1.2.0"
    )
    assert result.returncode == 0, result.stderr
    assert output == "publish=true\ntag=v1.2.0\n"

    result, _ = run_release(
        repository, REF="refs/tags/scm-v8.0.1", REF_NAME="scm-v8.0.1"
    )
    assert result.returncode != 0
    assert "does not match" in result.stderr


def test_existing_tag_must_point_to_checked_out_commit(repository):
    _, git, before = repository
    git("tag", "scm-v9.0.0")
    result, output = run_release(repository, EVENT_NAME="workflow_dispatch")
    assert result.returncode == 0, result.stderr
    assert output == "publish=true\ntag=scm-v9.0.0\n"

    git("tag", "-d", "scm-v9.0.0")
    git("tag", "scm-v9.0.0", before)
    result, _ = run_release(repository, EVENT_NAME="workflow_dispatch")
    assert result.returncode != 0
    assert "different commit" in result.stderr
