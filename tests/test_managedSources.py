"""Exercise managed guidance parity from a source checkout and a real wheel."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

import syncAgentInstructions as sync
from organiseMyProjects.managedSources import sourceApplies, sourcesForRole
from organiseMyProjects.manageProject import updateProject


@pytest.mark.parametrize("role", ["", "wow-addon"])
def testGuidanceInventoryParity(role):
    local = {target.as_posix(): source for source, target in sourcesForRole(role)}
    remote = {
        spec["targetPath"]: spec["sourceFile"]
        for spec in sync.SYNC_SPECS
        if sourceApplies(spec["targetPath"], role)
    }
    assert local == remote
    assert all(source.is_file() for source in local.values())
    assert "projectGuidelines.md" not in local


def testInstalledWheelGuidanceParity(tmp_path):
    """Build a real wheel and use the installed CLI outside the source tree."""
    root = Path(__file__).resolve().parent.parent
    checkout = tmp_path / "checkout"
    shutil.copytree(
        root,
        checkout,
        ignore=shutil.ignore_patterns(
            ".git", ".pytest_cache", "__pycache__", "build", "dist", "*.egg-info"
        ),
    )
    wheelDir = tmp_path / "wheels"
    subprocess.run(
        [
            sys.executable,
            "-m",
            "build",
            "--wheel",
            "--no-isolation",
            "-o",
            str(wheelDir),
        ],
        cwd=checkout,
        check=True,
        capture_output=True,
        text=True,
    )
    wheel = next(wheelDir.glob("*.whl"))
    installed = tmp_path / "installed"
    subprocess.run(
        [
            sys.executable,
            "-m",
            "pip",
            "install",
            "--no-deps",
            "--target",
            str(installed),
            str(wheel),
        ],
        check=True,
        capture_output=True,
        text=True,
    )

    # Compare both roles and verify that the installed module does not read
    # from the checkout, including when the CLI loads remote sync.
    for role in ("", "wow-addon"):
        sourceProject = tmp_path / ("sourceAddon" if role else "sourceProject")
        wheelProject = tmp_path / ("wheelAddon" if role else "wheelProject")
        for project in (sourceProject, wheelProject):
            project.mkdir()
            if role:
                (project / "Example.toc").write_text(
                    "## Interface: 16001\n## Title: Example\n"
                )
            (project / "README.md").write_text("# Example\n\nRun pytest.\n")

        updateProject(sourceProject)
        command = """
from pathlib import Path
import sys
from organiseMyProjects import manageProject
from organiseMyProjects.agentCheck import AgentCheckValidator
from organiseMyProjects.managedSources import sourcesForRole, sourceApplies
installed = Path(sys.argv[1])
project = Path(sys.argv[2])
role = sys.argv[3]
assert Path(manageProject.__file__).is_relative_to(installed)
assert all(source.is_relative_to(installed) for source, _ in sourcesForRole(role))
sync = manageProject._loadSyncModule()
assert {s["targetPath"] for s in sync.SYNC_SPECS if sourceApplies(s["targetPath"], role)} == {t.as_posix() for _, t in sourcesForRole(role)}
assert manageProject.main(["update", "--project", str(project), "--confirm"]) in (0, None)
report = AgentCheckValidator(project).runAll()
assert not report.failures, report.findings
snapshot = {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in project.rglob("*") if p.is_file()}
manageProject.main(["update", "--project", str(project), "--confirm"])
assert snapshot == {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in snapshot}
"""
        env = dict(os.environ, PYTHONPATH=str(installed))
        result = subprocess.run(
            [sys.executable, "-c", command, str(installed), str(wheelProject), role],
            cwd=tmp_path,
            env=env,
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, result.stdout + result.stderr
        for _source, target in sourcesForRole(role):
            assert (sourceProject / target).read_bytes() == (
                wheelProject / target
            ).read_bytes()
