#!/usr/bin/env python3
"""Fail if a tracked text file contains a hashed private repository name.

The digest list is config/forbidden_name_hashes.txt. A hit is printed as
`path:line` only. The matched text is not printed.

    python scripts/check_forbidden_names.py
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from forbidden_names import line_hits, load_hashes

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_HASHES = ROOT / "config" / "forbidden_name_hashes.txt"


def tracked_paths(root: Path) -> list[str]:
    proc = subprocess.run(
        ["git", "ls-files", "-z"],
        cwd=root,
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError("git ls-files failed")
    return [item.decode("utf-8") for item in proc.stdout.split(b"\0") if item]


def read_text(path: Path) -> str | None:
    data = path.read_bytes()
    if b"\0" in data:
        return None
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return None


def line_numbers(text: str, hashes: set[str]) -> list[int]:
    return [number for number, line in enumerate(text.splitlines(), 1) if line_hits(line, hashes)]


def scan_tracked(root: Path, hashes: set[str]) -> list[str]:
    hits: list[str] = []
    for rel in tracked_paths(root):
        text = read_text(root / rel)
        if text is None:
            continue
        posix = Path(rel).as_posix()
        hits.extend(f"{posix}:{number}" for number in line_numbers(text, hashes))
    return hits


def main(argv: list[str] | None = None) -> int:
    del argv
    try:
        hashes = load_hashes(DEFAULT_HASHES)
        hits = scan_tracked(ROOT, hashes)
    except (OSError, ValueError, RuntimeError):
        print("error: forbidden-name check could not run", file=sys.stderr)
        return 1
    if hits:
        print("forbidden-name check failed")
        for hit in hits:
            print(hit)
        return 1
    print("forbidden-name check passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
