"""Update reminders and DOC-003 use one discoverability rule."""

import logging
import subprocess

import pytest

from organiseMyProjects.agentCheck import AgentCheckValidator
from organiseMyProjects.manageProject import updateProject


@pytest.mark.parametrize(
    "relative,command,addon",
    [
        ("README.md", "pytest", False),
        (".github/additional-instructions.md", "python -m unittest", False),
        ("documentation/developer.md", "pytest tests", False),
        ("README.md", "luacheck", True),
        (".github/additional-instructions.md", "pre-commit run", True),
        ("README.md", "no command yet", False),
    ],
)
def testSetupReminderMatchesCheck(tmp_path, caplog, relative, command, addon):
    path = tmp_path / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("# Instructions\n\n" + command + "\n")
    if addon:
        (tmp_path / "Example.toc").write_text("## Title: Example\n")
    for _ in range(2):
        caplog.clear()
        with caplog.at_level(logging.INFO):
            updateProject(tmp_path)
        report = AgentCheckValidator(tmp_path).runAll()
        missing = any(f.ruleId == "DOC-003" for f in report.findings)
        assert ("project action required" in caplog.text) is missing


def testNestedProjectUsesRepositoryVerificationInstructions(tmp_path, caplog):
    subprocess.run(["git", "init", str(tmp_path)], check=True, capture_output=True)
    (tmp_path / ".github").mkdir()
    (tmp_path / ".github/additional-instructions.md").write_text(
        "# Instructions\n\nRun pytest.\n"
    )
    project = tmp_path / "projects/nested"
    project.mkdir(parents=True)
    with caplog.at_level(logging.INFO):
        updateProject(project)
    assert "project action required" not in caplog.text
    assert not any(
        f.ruleId == "DOC-003" for f in AgentCheckValidator(project).runAll().findings
    )


def _guidesCreate(root):
    docs = root / "documentation"
    docs.mkdir()
    (docs / "architecture.md").write_text("# Architecture\n")
    (docs / "testingProcess.md").write_text("# Testing\n")
    (root / ".github").mkdir()
    (root / ".github/additional-instructions.md").write_text(
        "# Instructions\n\nRun pytest.\n"
    )


def testMissingGuideNamesPathAndIgnoresLinksOutsideSection(tmp_path):
    from organiseMyProjects.documentationCheck import documentationFindings

    _guidesCreate(tmp_path)
    (tmp_path / "README.md").write_text(
        "# Example\n\n## Documentation\n\n[Testing](documentation/testingProcess.md)\n\n## Usage\n\n[Architecture](documentation/architecture.md)\n"
    )
    findings = documentationFindings(tmp_path, tmp_path)
    assert [(rule, path.name) for rule, _, path in findings] == [
        ("DOC-007", "architecture.md")
    ]


@pytest.mark.parametrize(
    "intro",
    [
        "",
        "## One\n\n## Two\n\n## Three\n\n## Documentation\n",
        "\n" * 80 + "## Documentation\n",
    ],
)
def testDocumentationSectionMustBeNearTop(tmp_path, intro):
    from organiseMyProjects.documentationCheck import documentationFindings

    (tmp_path / "README.md").write_text("# Example\n" + intro)
    assert "DOC-006" in {
        rule for rule, _, _ in documentationFindings(tmp_path, tmp_path)
    }


def testGuideLinksAndCompletedInstructionsPass(tmp_path):
    from organiseMyProjects.documentationCheck import documentationFindings

    _guidesCreate(tmp_path)
    (tmp_path / "README.md").write_text(
        "# Example\n\n## Documentation\n\n[Architecture][design]\n[Testing](documentation/testingProcess.md#verification)\n\n[design]: documentation/architecture.md\n"
    )
    assert not documentationFindings(tmp_path, tmp_path)


def testManagedGuidesCanUseLinkedIndex(tmp_path):
    from organiseMyProjects.documentationCheck import documentationFindings

    _guidesCreate(tmp_path)
    (tmp_path / "documentation/processIndex.md").write_text(
        "# Process\n\n[Testing](testingProcess.md)\n[Architecture](architecture.md)\n"
    )
    (tmp_path / "README.md").write_text(
        "# Example\n\n## Documentation\n\n[Process](documentation/processIndex.md)\n[Architecture](documentation/architecture.md)\n"
    )
    assert not documentationFindings(tmp_path, tmp_path)
    # The linked index cannot hide a project-owned guide's missing direct link.
    (tmp_path / "README.md").write_text(
        "# Example\n\n## Documentation\n\n[Process](documentation/processIndex.md)\n"
    )
    assert [path.name for _, _, path in documentationFindings(tmp_path, tmp_path)] == [
        "architecture.md"
    ]


def testReasonedExclusionOnlyAppliesToManagedGuides(tmp_path):
    from organiseMyProjects.documentationCheck import documentationFindings

    _guidesCreate(tmp_path)
    (tmp_path / "README.md").write_text(
        "# Example\n\n## Documentation\n\n<!-- OMPR-DOC-EXCLUDE: documentation/testingProcess.md | Contributor process is documented externally -->\n<!-- OMPR-DOC-EXCLUDE: documentation/architecture.md | Cannot hide a project guide -->\n"
    )
    assert [path.name for _, _, path in documentationFindings(tmp_path, tmp_path)] == [
        "architecture.md"
    ]


@pytest.mark.parametrize(
    "placeholder",
    [
        "Record the project's purpose, conventions and layout exceptions here.",
        "Document the actual build and test commands for this repository here.",
    ],
)
def testInstructionPlaceholdersWarn(tmp_path, placeholder):
    from organiseMyProjects.documentationCheck import documentationFindings

    _guidesCreate(tmp_path)
    (tmp_path / ".github/additional-instructions.md").write_text(
        "# Instructions\n\n" + placeholder
    )
    assert "DOC-008" in {
        rule for rule, _, _ in documentationFindings(tmp_path, tmp_path)
    }


def testExternalLinksAndCodeExamplesAreNotGuideNavigation(tmp_path):
    from organiseMyProjects.documentationCheck import documentationFindings

    _guidesCreate(tmp_path)
    (tmp_path / "README.md").write_text(
        "# Example\n\n```markdown\n## Documentation\n[Architecture](documentation/architecture.md)\n```\n\n## Documentation\n[External](https://example.com/architecture.md)\n[Anchor](#architecture)\n[Testing](documentation/testingProcess.md)\n"
    )
    assert [
        (rule, path.name) for rule, _, path in documentationFindings(tmp_path, tmp_path)
    ] == [("DOC-007", "architecture.md")]
