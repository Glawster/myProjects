"""Existing repositories can acquire the required OMP context safely."""

import subprocess
from pathlib import Path

import pytest

from myProjects.agentCheck import AgentCheckValidator
from myProjects.managedContent import (
    POLICY_MANAGED_OVERWRITE,
    managedContentBody,
)
from myProjects.managedSources import MANAGED_SOURCES
from myProjects.manageProject import FILE_OWNERSHIP, main, updateProject


@pytest.mark.parametrize("marker", [None, "package.json", "pyproject.toml", "main.py"])
def testExistingRepositoryUpdateThenCheck(tmp_path, monkeypatch, marker):
    subprocess.run(["git", "init", str(tmp_path)], check=True, capture_output=True)
    if marker:
        (tmp_path / marker).write_text("")
    monkeypatch.chdir(tmp_path)

    main(["update", "-y"])

    report = AgentCheckValidator(tmp_path).runAll()
    assert not report.failures, report.findings
    # Actual project test commands require the owner's input, explicitly explained
    # by update; no invented command is inserted merely to silence this warning.
    assert {finding.ruleId for finding in report.warnings} <= {"DOC-003", "DOC-008"}
    assert "## Status\n\nIdle" in (tmp_path / "project/currentIncrement.md").read_text()


def testDeployedReleaseGuideIsProjectNeutral(tmp_path, monkeypatch):
    """Consumers receive the release process without OMPR release history."""
    subprocess.run(["git", "init", str(tmp_path)], check=True, capture_output=True)
    monkeypatch.chdir(tmp_path)
    main(["update", "-y"])

    guide = tmp_path / "documentation" / "howToRelease.md"
    deployed = guide.read_text(encoding="utf-8")
    body, markerCount = managedContentBody(deployed)
    assert markerCount == 1
    assert "<!-- deployed from" not in body
    for history in (
        "version.py",
        "myProjects",
        "organiseMyProjects",
        "Glawster",
        "release 0.5",
        "0.3",
        "0.4",
    ):
        assert history not in body
    assert ".github/additional-instructions.md" in body
    assert "git fetch --tags" in body
    assert "never modify production" in body
    assert "scheduler and" in body
    assert "staging" in body
    assert FILE_OWNERSHIP["documentation/howToRelease.md"] == POLICY_MANAGED_OVERWRITE
    assert (
        "documentation/howToRelease.md",
        "documentation/howToRelease.md",
    ) in MANAGED_SOURCES
    assert not any(
        source == "documentation/releaseNotes.md" for source, _ in MANAGED_SOURCES
    )

    report = AgentCheckValidator(tmp_path).runAll()
    assert not report.failures, report.findings
    assert not any(
        finding.filePath and finding.filePath.name == "howToRelease.md"
        for finding in report.findings
    )

    snapshot = (guide.read_bytes(), guide.stat().st_mtime_ns)
    main(["update", "-y"])
    assert snapshot == (guide.read_bytes(), guide.stat().st_mtime_ns)

    consumerInstructions = tmp_path / ".github" / "additional-instructions.md"
    assert "myProjects/version.py" not in consumerInstructions.read_text(
        encoding="utf-8"
    )
    owned = (
        Path(__file__).resolve().parents[1] / ".github" / "additional-instructions.md"
    ).read_text(encoding="utf-8")
    assert "myProjects/version.py" in owned
    assert "`0.3`" in owned
    assert "`0.4`" in owned


def testUpdatePreservesContextAndIsIdempotent(tmp_path):
    paths = [
        "README.md",
        ".github/additional-instructions.md",
        "project/currentIncrement.md",
    ]
    for relative in paths:
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"# Custom {relative}\n")
    updateProject(tmp_path)
    snapshot = {
        path: (path.read_bytes(), path.stat().st_mtime_ns)
        for path in tmp_path.rglob("*")
        if path.is_file()
    }
    updateProject(tmp_path)
    assert snapshot == {
        path: (path.read_bytes(), path.stat().st_mtime_ns) for path in snapshot
    }
    for relative in paths:
        assert (tmp_path / relative).read_text() == f"# Custom {relative}\n"


def testUpdateScaffoldDryRun(tmp_path, caplog):
    import logging

    with caplog.at_level(logging.INFO):
        updateProject(tmp_path, dryRun=True)
    assert list(tmp_path.iterdir()) == []
    for relative in ["README.md", "additional-instructions.md", "currentIncrement.md"]:
        assert relative in caplog.text
    assert "project action required" in caplog.text


@pytest.mark.parametrize(
    "missing",
    ["README.md", ".github/additional-instructions.md", "project/currentIncrement.md"],
)
def testUpdateRepairsPartialScaffold(tmp_path, missing):
    updateProject(tmp_path)
    (tmp_path / missing).unlink()
    updateProject(tmp_path)
    assert (tmp_path / missing).is_file()
    assert not AgentCheckValidator(tmp_path).runAll().failures
