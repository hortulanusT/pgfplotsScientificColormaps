#!/usr/bin/env python3
"""Determine whether to release the checked-out commit and select its tag."""

import os
import re
import subprocess
from pathlib import Path


VERSION_PATTERN = re.compile(
    r'^SCIENTIFIC_COLOUR_MAPS_VERSION = "([0-9]+(?:\.[0-9]+)*)"$', re.MULTILINE
)


def version_from(text):
    match = VERSION_PATTERN.search(text)
    if not match:
        raise ValueError("Could not determine Scientific Colour Maps version")
    return match.group(1)


def git(*args):
    return subprocess.run(
        ["git", *args], check=True, text=True, stdout=subprocess.PIPE
    ).stdout.strip()


def main():
    version = version_from(Path("translate_colormaps.py").read_text(encoding="utf-8"))
    event = os.environ["EVENT_NAME"]
    ref = os.environ["REF"]
    if event == "workflow_dispatch":
        if ref != "refs/heads/main":
            raise SystemExit("Run the release workflow from main")
        tag = f"scm-v{version}"
    elif event == "push" and ref.startswith("refs/tags/"):
        tag = os.environ["REF_NAME"]
        if tag.startswith("scm-v") and tag != f"scm-v{version}":
            raise SystemExit(f"Tag {tag} does not match Scientific Colour Maps {version}")
    elif event == "push" and ref == "refs/heads/main":
        before = os.environ["BEFORE"]
        previous = git("show", f"{before}:translate_colormaps.py")
        if version_from(previous) == version:
            with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
                output.write("publish=false\n")
            print("Scientific Colour Maps version is unchanged")
            return
        tag = f"scm-v{version}"
    else:
        raise SystemExit(f"Unsupported release event or ref: {event}, {ref}")

    existing_tag = subprocess.run(
        ["git", "show-ref", "--verify", "--quiet", f"refs/tags/{tag}"]
    )
    if existing_tag.returncode not in (0, 1):
        raise SystemExit(f"Could not check whether tag {tag} exists")
    if existing_tag.returncode == 0 and git("rev-list", "-n", "1", f"refs/tags/{tag}") != git("rev-parse", "HEAD"):
        raise SystemExit(f"Tag {tag} already points to a different commit")
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
        output.write(f"publish=true\ntag={tag}\n")
    print(f"Publishing {tag}")


if __name__ == "__main__":
    main()
