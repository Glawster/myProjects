#!/usr/bin/env python3
"""Write one marker line when --confirm or -y is set.

Without either flag the target file is left unchanged. --yes is rejected.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

OBSOLETE_YES_MESSAGE = (
    "--yes is obsolete. Use --confirm or -y to apply changes. "
    "The default is a preview."
)


def main(argv: list[str]) -> int:
    """Preview or apply a one-line write."""
    if "--yes" in argv:
        print(OBSOLETE_YES_MESSAGE, file=sys.stderr)
        return 2
    parser = argparse.ArgumentParser(description="Write one marker line.")
    parser.add_argument("target", type=Path)
    parser.add_argument(
        "-y",
        "--confirm",
        action="store_true",
        help="Write the file. The default is a preview.",
    )
    args = parser.parse_args(argv)
    if not args.confirm:
        print(f"preview: would write {args.target}", file=sys.stderr)
        return 0
    args.target.write_text("applied\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
