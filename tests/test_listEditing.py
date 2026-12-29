"""List-editing guide deployment, check rules and UI-001."""

from pathlib import Path
from unittest.mock import patch

from myProjects.agentCheck import AgentCheckValidator
from myProjects.guiNamingLinter import fileCheck, findingDescribe
from myProjects.managedContent import (
    POLICY_MANAGED_OVERWRITE,
    managedContentBody,
    managedContentBuild,
)
from myProjects.managedSources import ADDON_EXCLUDED, MANAGED_SOURCES
from myProjects.manageProject import FILE_OWNERSHIP, createProject, updateProject

ROOT = Path(__file__).resolve().parents[1]
GUIDE = "documentation/listEditingInteraction.md"
LIST_SENTENCE = (
    "Read `documentation/listEditingInteraction.md` before implementing "
    "or reviewing a list or table interface."
)


def _guideSource() -> str:
    return (ROOT / GUIDE).read_text(encoding="utf-8")


def _ruleMessages(root: Path, ruleId: str) -> list[str]:
    report = AgentCheckValidator(root).runAll()
    return [finding.message for finding in report.findings if finding.ruleId == ruleId]


def _uiFindings(tmp_path: Path, source: str) -> list[tuple[str, str, int]]:
    path = tmp_path / "board.py"
    path.write_text(source, encoding="utf-8")
    return [item for item in fileCheck(str(path)) if item[1] == "UI-001"]


def testGuideDescribesTheInteractionModel():
    """The canonical guide covers the required list-editing behaviour."""
    text = _guideSource()
    for phrase in (
        "A list or table is the primary view",
        "a        add",
        "e        edit",
        "d        delete or remove",
        "Enter    open, select or confirm",
        "Esc      cancel",
        "Space    toggle",
        "Add...",
        "require confirmation",
        "truncation",
        "consistent width",
        "Title Case",
        "sentence case",
        "Never change the casing",
        "contrasts with the",
        "colour alone",
        "ompr-list-edit: exception",
        "also apply to desktop",
        "compact and contextual",
    ):
        assert phrase in text
    assert LIST_SENTENCE in (ROOT / ".github" / "agent-instructions.md").read_text(
        encoding="utf-8"
    )
    assert (
        "[List Editing Interaction Standard](documentation/listEditingInteraction.md)"
        in (ROOT / "README.md").read_text(encoding="utf-8")
    )
    assert "UI-001" in (ROOT / "documentation" / "linter.md").read_text(
        encoding="utf-8"
    )
    assert FILE_OWNERSHIP[GUIDE] == POLICY_MANAGED_OVERWRITE
    assert (GUIDE, GUIDE) in MANAGED_SOURCES
    assert GUIDE in ADDON_EXCLUDED
    assert f"include {GUIDE}" in (ROOT / "MANIFEST.in").read_text(encoding="utf-8")


def testCreateDeploysGuideAndAgentReference(tmp_path):
    """A new project receives the managed guide and the agent instruction."""
    project = tmp_path / "sampleProject"
    with patch("myProjects.manageProject.subprocess.run"):
        createProject(str(project))

    deployed = (project / GUIDE).read_text(encoding="utf-8")
    assert deployed == managedContentBuild(_guideSource())
    assert LIST_SENTENCE in (project / ".github" / "agent-instructions.md").read_text(
        encoding="utf-8"
    )


def testUpdateRefreshesGuideAndPreservesOwnedContent(tmp_path):
    """Update replaces a stale guide, then a second update changes nothing."""
    readme = tmp_path / "README.md"
    extra = tmp_path / ".github" / "additional-instructions.md"
    readme.write_text("# Mine\n", encoding="utf-8")
    extra.parent.mkdir(parents=True)
    extra.write_text("# Extra\n", encoding="utf-8")
    guide = tmp_path / GUIDE
    guide.parent.mkdir(parents=True)
    guide.write_text("# Outdated list guide\n", encoding="utf-8")

    updateProject(tmp_path)

    expected = managedContentBuild(_guideSource())
    assert guide.read_text(encoding="utf-8") == expected
    assert readme.read_text(encoding="utf-8") == "# Mine\n"
    assert extra.read_text(encoding="utf-8") == "# Extra\n"
    instructions = (tmp_path / ".github" / "agent-instructions.md").read_text(
        encoding="utf-8"
    )
    assert LIST_SENTENCE in instructions
    assert "DOC-009" not in _ruleMessages(tmp_path, "DOC-009")
    assert not any(
        "listEditingInteraction.md" in message
        for message in _ruleMessages(tmp_path, "ENT-004")
    )

    snapshot = {
        path: (path.read_bytes(), path.stat().st_mtime_ns)
        for path in (
            guide,
            tmp_path / ".github" / "agent-instructions.md",
            readme,
            extra,
        )
    }
    updateProject(tmp_path)
    assert snapshot == {
        path: (path.read_bytes(), path.stat().st_mtime_ns) for path in snapshot
    }


def testCheckReportsMissingAndStaleGuide(tmp_path):
    """DOC-009 names a missing guide and a body that differs from canonical."""
    assert _ruleMessages(tmp_path, "DOC-009") == [
        "managed list-editing guide is missing"
    ]

    guide = tmp_path / GUIDE
    guide.parent.mkdir(parents=True)
    guide.write_text("# Different guide\n", encoding="utf-8")
    assert _ruleMessages(tmp_path, "DOC-009") == ["managed list-editing guide is stale"]

    guide.write_text(managedContentBuild(_guideSource()), encoding="utf-8")
    assert _ruleMessages(tmp_path, "DOC-009") == []
    body, markerCount = managedContentBody(guide.read_text(encoding="utf-8"))
    assert markerCount == 1
    assert body == managedContentBody(_guideSource())[0]


def testCheckReportsMissingAgentReference(tmp_path):
    """ENT-004 requires the list-editing sentence in agent instructions."""
    instructions = tmp_path / ".github" / "agent-instructions.md"
    instructions.parent.mkdir(parents=True)
    instructions.write_text(
        "Read `documentation/requirementsManagement.md`.\n"
        "Read `documentation/repositoryLayout.md` before adding or moving "
        "repository content.\n",
        encoding="utf-8",
    )
    guide = tmp_path / GUIDE
    guide.parent.mkdir(parents=True)
    guide.write_text(managedContentBuild(_guideSource()), encoding="utf-8")

    messages = _ruleMessages(tmp_path, "ENT-004")
    assert any(LIST_SENTENCE in message for message in messages)


def testWowAddonSkipsTheListEditingGuide(tmp_path):
    """An addon does not receive the guide and check does not require it."""
    (tmp_path / "Addon.toc").write_text("## Interface: 120001\n", encoding="utf-8")
    assert _ruleMessages(tmp_path, "DOC-009") == []

    updateProject(tmp_path)
    assert not (tmp_path / GUIDE).exists()
    assert _ruleMessages(tmp_path, "DOC-009") == []


def testUi001ReportsOnlyAnUnboundListScreen(tmp_path):
    """A list screen needs bindings or an exception; other classes stay clean."""
    compliant = _uiFindings(
        tmp_path,
        "class BoardScreen(Screen):\n"
        "    BINDINGS = [('a', 'actionAdd', 'Add')]\n"
        "\n"
        "    def compose(self):\n"
        "        yield DataTable()\n",
    )
    assert compliant == []

    missing = _uiFindings(
        tmp_path,
        "class BoardScreen(Screen):\n"
        "    def compose(self):\n"
        "        yield DataTable()\n",
    )
    assert missing == [("BoardScreen", "UI-001", 1)]

    empty = _uiFindings(
        tmp_path,
        "class BoardScreen(Screen):\n"
        "    BINDINGS = []\n"
        "\n"
        "    def compose(self):\n"
        "        yield ListView()\n",
    )
    assert empty == [("BoardScreen", "UI-001", 1)]

    excused = _uiFindings(
        tmp_path,
        "class BoardScreen(Screen):\n"
        "    # ompr-list-edit: exception\n"
        "    def compose(self):\n"
        "        yield DataTable()\n",
    )
    assert excused == []

    plain = _uiFindings(
        tmp_path,
        "class DetailScreen(Screen):\n"
        "    def compose(self):\n"
        "        yield Label('detail')\n",
    )
    assert plain == []

    application = _uiFindings(
        tmp_path,
        "class StyleMockupApp(App):\n"
        "    def compose(self):\n"
        "        yield DataTable()\n"
        "        yield ListView()\n",
    )
    assert application == []

    shared = _uiFindings(
        tmp_path,
        "shared = [('a', 'actionAdd', 'Add')]\n"
        "\n"
        "\n"
        "class BoardScreen(Screen):\n"
        "    BINDINGS = shared\n"
        "\n"
        "    def compose(self):\n"
        "        yield ListView()\n",
    )
    assert shared == []

    dialog = _uiFindings(
        tmp_path,
        "class ConfirmMove(ModalScreen):\n"
        "    def compose(self):\n"
        "        yield Label('move')\n",
    )
    assert dialog == []

    ruleId, message = findingDescribe("BoardScreen", "UI-001")
    assert ruleId == "UI-001"
    assert message == (
        "Textual list or table screen 'BoardScreen' defines no key bindings"
    )

    for relative in ("myProjects/myBoardTui.py", "myProjects/styleMockup.py"):
        own = [
            item
            for item in fileCheck(str(ROOT / relative))
            if len(item) > 1 and item[1] == "UI-001"
        ]
        assert own == []
