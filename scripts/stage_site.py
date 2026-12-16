#!/usr/bin/env python3
"""Copy the public website into a staging directory by exclusion.

GitHub Pages for this repository is published only from the Actions workflow.
The workflow uploads this directory, not the git branch. A new root directory
that holds a section is included unless its name is listed below.

Root classification (publish / do not publish):

Publish — website content:
  404.html, index.html, feed.xml, robots.txt, sitemap.xml
  about/, assets/, comparisons/, courses/, daily-reports/, dashboards/,
  datasets/, economics-2030/, enlightenment/, methods/, projects/,
  public-finance/, replications/, research/, trove-quant/, updated-results/
  Any other root file or directory that is not excluded below.

Do not publish — repository documents, tooling, and Hugging Face sources:
  Every root name that starts with "." (.git, .github, .gitignore, .venv, ...)
  Every root *.md (AUTH_HANDOFF.md, CHANGELOG.md, CODE_OF_CONDUCT.md,
    CONTRIBUTING.md, DEPLOYMENT_REPORT.md, README.md, SECURITY.md,
    final_publish_checklist.md, upload_checklist.md,
    website_upload_and_deploy_checklist.md, and any later checklist)
  apps/          Hugging Face Space source
  build/         Hugging Face dataset staging source
  content/       page-generator inputs, not a served route
  docs/          repository documentation
  manifests/     inventory and release records
  scripts/       generators and checks
  tests/         tests, if a root tests directory is added
  CITATION.cff   citation metadata for the repository
  deployment.yaml  deployment record, not a page
  LICENSE        repository license, not a site page
  Makefile       local build entry point
  requirements-dev.txt  developer dependencies
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Directory names at the repository root that are not part of the website.
EXCLUDE_DIRS = {
    "apps",
    "build",
    "content",
    "docs",
    "manifests",
    "scripts",
    "tests",
}

# Files at the repository root that are not part of the website.
# Root Markdown is excluded by suffix, so checklists do not need to be listed.
EXCLUDE_FILES = {
    "CITATION.cff",
    "LICENSE",
    "Makefile",
    "deployment.yaml",
    "requirements-dev.txt",
}


def include_root(entry: Path) -> bool:
    """Whether this repository-root entry belongs in the Pages artifact."""
    name = entry.name
    if name.startswith("."):
        return False
    if entry.is_dir():
        return name not in EXCLUDE_DIRS
    if name in EXCLUDE_FILES or name.lower().endswith(".md"):
        return False
    return True


def _ignore(directory: str, names: list[str]) -> set[str]:
    skipped = set()
    for name in names:
        if name.startswith(".") or name == "__pycache__" or name.endswith((".pyc", ".pyo")):
            skipped.add(name)
    return skipped


def stage(dest: Path, root: Path = ROOT) -> list[str]:
    """Replace dest with a copy of the public site. Returns published root names."""
    root = root.resolve()
    dest = dest.resolve()
    if dest == root or dest in root.parents:
        raise SystemExit(f"Refusing to stage over the repository: {dest}")
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    published: list[str] = []
    for entry in sorted(root.iterdir(), key=lambda path: path.name.lower()):
        if not include_root(entry):
            continue
        target = dest / entry.name
        if entry.is_dir():
            shutil.copytree(entry, target, ignore=_ignore, symlinks=False)
        else:
            shutil.copy2(entry, target)
        published.append(entry.name)
    return published


def main() -> None:
    parser = argparse.ArgumentParser(description="Stage the public website by exclusion.")
    parser.add_argument("dest", nargs="?", default="_site", help="Staging directory (default: _site)")
    args = parser.parse_args()
    dest = Path(args.dest)
    if not dest.is_absolute():
        dest = Path.cwd() / dest
    published = stage(dest)
    print(f"staged {len(published)} root entries into {dest}")
    print("published: " + ", ".join(published))


if __name__ == "__main__":
    sys.exit(main())
