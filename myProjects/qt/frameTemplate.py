"""Qt frame template.

A standard save proceeds without a CLI ``--confirm`` flag. A destructive
action still calls the ask callback and does not save. Importing this module
does not import PySide6. The widget class is built when PySide6 is installed.
"""

from collections.abc import Callable

from myProjects.interactionPolicy import needsConfirmation, writesEnabled


def actionDecision(action: str, confirm: bool = False) -> str:
    """Return ``proceed``, ``confirm`` or ``refuse`` for one Qt button action."""
    if not writesEnabled("qt", confirm):
        return "refuse"
    if needsConfirmation(action):
        return "confirm"
    return "proceed"


def actionApply(
    action: str,
    save: Callable[[], None],
    ask: Callable[[], None],
    confirm: bool = False,
) -> str:
    """Save a standard action, or ask before a destructive one.

    ``save`` and ``ask`` are callbacks supplied by the button handler. Neither
    runs when the policy refuses the write.
    """
    decision = actionDecision(action, confirm)
    if decision == "proceed":
        save()
    elif decision == "confirm":
        ask()
    return decision


def frameTemplateBuild():
    """Return the frame class. PySide6 is imported only here."""
    from PySide6.QtWidgets import QLabel

    from .baseFrame import BaseFrame

    class FrameTemplate(BaseFrame):
        def __init__(self, parent=None):
            super().__init__(parent, title="Frame Template", actionButtonText="Run")

        def createMainArea(self):
            self.contentLayout.addWidget(QLabel("Main Area Content", self))

        def onAction(self):
            """Save. A destructive handler passes that action to actionApply."""

            def save() -> None:
                self.statusMessage.showMessage("Saved.")

            def ask() -> None:
                self.statusMessage.showMessage(
                    "Confirm this action before it is saved."
                )

            actionApply("save", save, ask)

    return FrameTemplate


try:
    FrameTemplate = frameTemplateBuild()
except ModuleNotFoundError as exc:
    missing = exc.name or ""
    if missing != "PySide6" and not missing.startswith("PySide6."):
        raise
    FrameTemplate = None


def main():
    from PySide6.QtWidgets import QApplication

    if FrameTemplate is None:
        raise ModuleNotFoundError("PySide6")
    app = QApplication.instance() or QApplication([])
    frame = FrameTemplate()
    frame.show()
    app.exec()


if __name__ == "__main__":
    main()
