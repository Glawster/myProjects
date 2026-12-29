"""Write defaults for the CLI, the TUI and Qt.

A TUI or Qt session is already an explicit editing context, so a standard
save proceeds without a CLI ``--confirm`` flag. A CLI write still waits for
that flag. Destructive actions keep their own confirmation on every surface.
"""

SURFACES = frozenset({"cli", "tui", "qt"})
DESTRUCTIVE_ACTIONS = frozenset({"delete", "move", "remove"})


def writesEnabled(surface: str, confirm: bool = False) -> bool:
    """Return whether a standard write may proceed on this surface.

    ``confirm`` is the CLI flag. Interactive surfaces ignore it.
    """
    if surface not in SURFACES:
        raise ValueError(f"unknown surface: {surface}")
    if surface == "cli":
        return bool(confirm)
    return True


def needsConfirmation(action: str) -> bool:
    """Return whether this action asks before it changes stored data.

    The answer does not depend on the surface. A standard save or edit does
    not add a second prompt. Delete, remove and move still ask.
    """
    return action in DESTRUCTIVE_ACTIONS
