#!/usr/bin/env python3
"""Download the public progress file and print only its HTTP status.

Any status other than 200, including a missing file, writes nothing. The body
is never printed. This command exits 0 either way so a missing file can leave
the published snapshot unchanged.
"""

from __future__ import annotations

import argparse
import sys
import urllib.error
import urllib.request
from pathlib import Path

PUBLIC_URL = (
    "https://huggingface.co/datasets/ShawnChamberlain/enlightenment-progress"
    "/resolve/main/progress_public.json"
)


def fetch(url: str, output: Path | None, opener=None, timeout: float = 30) -> int:
    """Return the HTTP status. Write the body only when the status is 200."""
    open_url = opener or urllib.request.urlopen
    request = urllib.request.Request(url, method="GET")
    try:
        with open_url(request, timeout=timeout) as response:
            status = int(getattr(response, "status", None) or response.getcode())
            body = response.read() if status == 200 else b""
    except urllib.error.HTTPError as exc:
        status = int(exc.code)
        body = b""
    except urllib.error.URLError:
        status = 0
        body = b""
    if status == 200 and output is not None:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(body)
    return status


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--url", default=PUBLIC_URL)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--timeout", type=float, default=30)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    status = fetch(args.url, args.output, timeout=args.timeout)
    print(status)
    return 0


if __name__ == "__main__":
    sys.exit(main())
