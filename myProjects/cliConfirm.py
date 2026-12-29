"""Shared confirmation contract for mutating command-line tools.

A mutating command previews until ``--confirm`` or ``-y`` is set. ``-y`` is
the short form of ``--confirm``. Either one alone applies the change.
``--yes`` is the obsolete apply flag and is rejected with a message that
names the replacement.
"""

from __future__ import annotations

import sys

OBSOLETE_YES_MESSAGE = (
    "--yes is obsolete. Use --confirm or -y to apply changes. "
    "The default is a preview."
)


def obsoleteYesReject(argv: list[str]) -> None:
    """Exit when ``--yes`` is present. Other arguments are left untouched."""
    if "--yes" not in argv:
        return
    print(OBSOLETE_YES_MESSAGE, file=sys.stderr)
    raise SystemExit(2)
