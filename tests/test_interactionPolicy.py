"""UI write defaults and the unchanged CLI confirm gate."""

import ast
import asyncio
import importlib.util
from pathlib import Path

import pytest
from test_myBoard import boardFixture

from myProjects.interactionPolicy import (
    DESTRUCTIVE_ACTIONS,
    needsConfirmation,
    writesEnabled,
)
from myProjects.myBoard import main
from myProjects.qt.frameTemplate import actionApply, actionDecision
from myProjects.requirementBoard import RequirementUpdate

REQUIRES_TEXTUAL = pytest.mark.skipif(
    importlib.util.find_spec("textual") is None,
    reason="textual is not installed; run in the ompr Conda environment",
)

ROOT = Path(__file__).resolve().parents[1]


def testWritesAreEnabledForInteractiveSurfaces():
    """TUI and Qt standard writes do not need the CLI confirm flag."""
    for surface in ("tui", "qt"):
        assert writesEnabled(surface) is True
        assert writesEnabled(surface, confirm=False) is True
        assert writesEnabled(surface, confirm=True) is True
    assert writesEnabled("cli", confirm=False) is False
    assert writesEnabled("cli", confirm=True) is True


def testUnknownSurfaceIsRejected():
    with pytest.raises(ValueError, match="unknown surface"):
        writesEnabled("web")


def testDestructiveActionsAskOnEverySurface():
    """Delete, remove and move ask. A standard save does not."""
    for action in DESTRUCTIVE_ACTIONS:
        assert needsConfirmation(action) is True
    for action in ("save", "edit", "create"):
        assert needsConfirmation(action) is False


def testQtStandardSaveRunsAndDestructiveActionAsks():
    """The template callbacks follow the policy without constructing Qt."""
    saved: list[str] = []
    asked: list[str] = []

    def save() -> None:
        saved.append("save")

    def ask() -> None:
        asked.append("ask")

    assert actionDecision("save") == "proceed"
    assert actionDecision("save", confirm=False) == "proceed"
    assert actionApply("save", save, ask) == "proceed"
    assert saved == ["save"]
    assert asked == []

    assert actionDecision("move") == "confirm"
    assert actionApply("delete", save, ask, confirm=False) == "confirm"
    assert saved == ["save"]
    assert asked == ["ask"]


def testQtRefuseSkipsBothCallbacks(monkeypatch):
    """A refused write does not save and does not ask."""
    monkeypatch.setattr(
        "myProjects.qt.frameTemplate.writesEnabled",
        lambda surface, confirm=False: False,
    )
    calls: list[str] = []
    assert (
        actionApply(
            "save",
            lambda: calls.append("save"),
            lambda: calls.append("ask"),
        )
        == "refuse"
    )
    assert calls == []


def testQtTemplateImportDoesNotRequirePySide6():
    """The module body does not import PySide6. The class build does."""
    source = (ROOT / "myProjects" / "qt" / "frameTemplate.py").read_text(
        encoding="utf-8"
    )
    tree = ast.parse(source)
    topLevel = []
    for node in tree.body:
        if isinstance(node, ast.Import):
            topLevel.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            topLevel.append(node.module)
    assert "PySide6" not in topLevel
    assert not any(name.startswith("PySide6.") for name in topLevel)
    assert "actionApply" in source


def testCliEditStillRefusesWithoutConfirm(tmp_path: Path):
    """A non-UI edit leaves the requirement unchanged until --confirm."""
    root = boardFixture(tmp_path)
    feature = root / "project" / "requirements" / "features" / "003-third.md"
    before = feature.read_text(encoding="utf-8")
    outcome = "As a tester, I need a CLI edit so that confirm stays required."
    assert (
        main(
            [
                "--project",
                str(root),
                "edit",
                "003",
                "--outcome",
                outcome,
            ]
        )
        == 0
    )
    assert feature.read_text(encoding="utf-8") == before
    assert (
        main(
            [
                "--project",
                str(root),
                "edit",
                "003",
                "--outcome",
                outcome,
                "--confirm",
            ]
        )
        == 0
    )
    assert outcome in feature.read_text(encoding="utf-8")


@REQUIRES_TEXTUAL
def testTuiStandardSaveWritesWithoutCliConfirm(tmp_path: Path):
    """Save writes a staged edit and does not open the destructive dialog."""
    from textual.widgets import ListView

    from myProjects.myBoardTui import BoardApp, ConfirmMove

    root = boardFixture(tmp_path)
    feature = root / "project" / "requirements" / "features" / "003-third.md"
    outcome = "As a tester, I need a saved card so that the TUI can write it."

    async def verify():
        app = BoardApp(root)
        async with app.run_test(size=(140, 36)) as pilot:
            backlog = None
            for _attempt in range(20):
                await pilot.pause()
                backlog = app.query_one("#list-Backlog", ListView)
                if backlog.children:
                    break
            assert backlog is not None and backlog.children
            app.stageEdit("003", RequirementUpdate(outcome=outcome))
            await pilot.press("s")
            for _attempt in range(20):
                await pilot.pause()
                if outcome in feature.read_text(encoding="utf-8"):
                    break
            assert outcome in feature.read_text(encoding="utf-8")
            assert not isinstance(app.screen, ConfirmMove)
            assert app.stagedEdit is None

    asyncio.run(verify())
