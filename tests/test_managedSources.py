"""Exercise managed guidance parity from a source checkout and a real wheel."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

import syncAgentInstructions as sync
from organiseMyProjects.managedSources import sourceApplies, sourcesForRole
from organiseMyProjects.manageProject import migrateProject, updateProject
from organiseMyProjects.runtimeDeployment import runtimeFiles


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
            "--no-isolation",
            "-o",
            str(wheelDir),
        ],
        cwd=checkout,
        check=True,
        capture_output=True,
        text=True,
    )
    assert list(wheelDir.glob("*.tar.gz"))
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
            # Existing consumers own their application, setup instructions and
            # planning content even when managed guidance is refreshed.
            (project / ".github").mkdir()
            (project / ".github/additional-instructions.md").write_text(
                "# Consumer instructions\n\nUse temporary fixtures; run pytest.\n"
            )
            (project / "consumer.lua").write_text("-- consumer-owned application\n")
            if not role:
                (project / "myStyles.css").write_text("/* custom theme */\n")

        migrateProject(sourceProject)
        updateProject(sourceProject, localRuntime=True if not role else None)
        command = """
from pathlib import Path
import base64
import sys
from unittest.mock import patch
from organiseMyProjects import manageProject
from organiseMyProjects.agentCheck import AgentCheckValidator
from organiseMyProjects.managedSources import sourcesForRole, sourceApplies
from organiseMyProjects.managedContent import managedContentBody
from organiseMyProjects.runtimeDeployment import runtimeFiles
installed = Path(sys.argv[1])
project = Path(sys.argv[2])
role = sys.argv[3]
# Isolate CLI logging as well as project writes in the subprocess.
patch.object(Path, "home", return_value=project.parent / "home").start()
assert Path(manageProject.__file__).is_relative_to(installed)
assert all(source.is_relative_to(installed) for source, _ in sourcesForRole(role))
sync = manageProject._loadSyncModule()
assert {s["targetPath"] for s in sync.SYNC_SPECS if sourceApplies(s["targetPath"], role)} == {t.as_posix() for _, t in sourcesForRole(role)}
assert manageProject.main(["migrate", "--project", str(project), "--confirm"]) in (0, None)
flags = ["--runtime"] if not role else []
before = {p: p.read_bytes() for p in project.rglob("*") if p.is_file()}
manageProject.main(["update", "--project", str(project), *flags])
assert before == {p: p.read_bytes() for p in project.rglob("*") if p.is_file()}
assert manageProject.main(["update", "--project", str(project), "--confirm", *flags]) in (0, None)
if not role:
    assert (project / "myStyles.css").read_text() == "/* custom theme */\\n"
    assert all(source.is_relative_to(installed) and (project / target).is_file() for source, target in runtimeFiles())
else:
    assert not (project / "ompr").exists()
    assert not (project / "myStyles.css").exists()
report = AgentCheckValidator(project).runAll()
assert not report.failures, report.findings
assert manageProject.main(["check", "--project", str(project)]) == 0
# Exercise the installed remote CLI and actual syncRepo; substitute only the
# GitHub boundary. Compare resulting files to the local update, ignoring
# the intentionally different provenance markers.
remote = {}
def getFile(repo, path, headers, ref=None):
    if path not in remote:
        return None
    return {"sha": "existing", "content": base64.b64encode(remote[path].encode()).decode()}
def putFile(repo, path, content, *args, **kwargs):
    remote[path] = content
with (
    patch.object(sync, "configLoadToken", return_value="fixture-token"),
    patch.object(sync, "configSaveToken"),
    patch.object(sync, "getTargetRepos", return_value=["owner/Example"]),
    patch.object(sync, "getRepoRole", return_value=role),
    patch.object(sync, "getRemoteFile", side_effect=getFile),
    patch.object(sync, "getDefaultBranch", return_value="main"),
    patch.object(sync, "getBranchHeadSha", return_value="head"),
    patch.object(sync, "createBranch"),
    patch.object(sync, "putRemoteFile", side_effect=putFile) as put,
    patch.object(sys, "argv", ["syncAgentInstructions.py"]),
):
    sync.main()
    assert not remote
    sys.argv.append("--confirm")
    sync.main()
    expected = {target.as_posix(): (project / target).read_text() for _, target in sourcesForRole(role)}
    assert remote.keys() == expected.keys()
    for path, content in expected.items():
        assert managedContentBody(remote[path]) == managedContentBody(content)
    assert put.call_count == len(expected)
    # A local-update marker on the remote must not cause another sync write.
    remote.update(expected)
    sync.main()
    assert put.call_count == len(expected)
assert (project / ".github/additional-instructions.md").read_text() == "# Consumer instructions\\n\\nUse temporary fixtures; run pytest.\\n"
assert (project / "consumer.lua").read_text() == "-- consumer-owned application\\n"
snapshot = {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in project.rglob("*") if p.is_file()}
manageProject.main(["update", "--project", str(project), "--confirm"])
assert snapshot == {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in project.rglob("*") if p.is_file()}
if not role:
    # Adopt the canonical stylesheet only after the project-owned copy is removed.
    (project / "myStyles.css").unlink()
    manageProject.main(["update", "--project", str(project), "--confirm"])
    assert managedContentBody((project / "myStyles.css").read_text())[1] == 1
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
        if not role:
            for _source, target in runtimeFiles():
                assert (sourceProject / target).read_bytes() == (
                    wheelProject / target
                ).read_bytes()
            assert (
                sourceProject / "myStyles.css"
            ).read_text() == "/* custom theme */\n"
            (sourceProject / "myStyles.css").unlink()
            updateProject(sourceProject)
            assert (sourceProject / "myStyles.css").read_bytes() == (
                wheelProject / "myStyles.css"
            ).read_bytes()
