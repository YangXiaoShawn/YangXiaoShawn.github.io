#!/usr/bin/env python3
"""Match private repository names by hash, without storing the names.

The repository keeps lowercase SHA-256 hex digests only. A name is normalized
by lowercasing it and deleting every character that is not a letter or digit.
The checker splits text the same way, then hashes each token and each join of
adjacent tokens (so foo-bar, foo_bar and foo/bar all become foobar).

A hit is reported as a file and a line. The matched text is not printed.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

# Longest name in the digest list is five tokens. Six leaves one token of room.
MAX_WINDOW = 6
TOKEN_RE = re.compile(r"[0-9A-Za-z]+")
DIGEST_RE = re.compile(r"[0-9a-f]{64}")


def digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def normalize_name(text: str) -> str:
    """Lowercase and join every letter-or-digit token. Separators disappear."""
    return "".join(TOKEN_RE.findall(text.lower()))


def windows(text: str, max_window: int = MAX_WINDOW) -> list[str]:
    """Lowercase tokens and the joins of up to max_window adjacent tokens."""
    tokens = TOKEN_RE.findall(text.lower())
    found: list[str] = []
    for start in range(len(tokens)):
        joined = ""
        end = min(len(tokens), start + max_window)
        for index in range(start, end):
            joined += tokens[index]
            found.append(joined)
    return found


def line_hits(text: str, hashes: set[str], max_window: int = MAX_WINDOW) -> bool:
    if not hashes:
        return False
    for candidate in windows(text, max_window):
        if digest(candidate) in hashes:
            return True
    return False


def load_hashes(path: Path) -> set[str]:
    """Read one lowercase SHA-256 digest per line. Blank lines and # comments are ignored."""
    if not path.is_file():
        raise FileNotFoundError(path)
    hashes: set[str] = set()
    for line_no, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if not DIGEST_RE.fullmatch(line):
            raise ValueError(f"{path.name}:{line_no}: digest must be 64 lowercase hex characters")
        if line in hashes:
            raise ValueError(f"{path.name}:{line_no}: duplicate digest")
        hashes.add(line)
    if not hashes:
        raise ValueError(f"{path.name}: no digests")
    return hashes
