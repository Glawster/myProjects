"""Confirmation flags for mutating commands, in Bash, Python and PHP."""

import sys
from pathlib import Path

import pytest

import syncAgentInstructions
from myProjects import manageProject
from myProjects.cliConfirm import OBSOLETE_YES_MESSAGE
from myProjects.languageFormat import languagesDetect
from myProjects.managedContent import managedContentBody
from myProjects.myBoard import main as boardMain

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "tests" / "data" / "cliSafety"
EXAMPLES = (
    ["bash", str(DATA / "mutate.sh")],
    [sys.executable, str(DATA / "mutate.py")],
    ["php", str(DATA / "mutate.php")],
)


def _files(root: Path) -> dict[str, bytes]:
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in root.rglob("*")
        if path.is_file() and ".git" not in path.relative_to(root).parts
    }


def _run(command: list[str], target: Path, *flags: str):
    import subprocess

    return subprocess.run(
        [*command, str(target), *flags],
        capture_output=True,
        text=True,
        check=False,
    )


def testExamplesLeaveTheFileUntouchedWithoutConfirmation(tmp_path: Path):
    """An unconfirmed mutating command does not write the fixture."""
    for index, command in enumerate(EXAMPLES):
        root = tmp_path / str(index)
        root.mkdir()
        target = root / "keep.txt"
        target.write_text("original\n", encoding="utf-8")
        before = target.read_bytes()
        result = _run(command, target)
        assert result.returncode == 0, result.stderr
        assert target.read_bytes() == before
        assert "preview:" in result.stderr


def testEitherConfirmFlagWritesTheSameBytes(tmp_path: Path):
    """--confirm and -y perform the same write."""
    for index, command in enumerate(EXAMPLES):
        root = tmp_path / str(index)
        root.mkdir()
        confirmed = root / "confirmed.txt"
        short = root / "short.txt"
        confirmedResult = _run(command, confirmed, "--confirm")
        shortResult = _run(command, short, "-y")
        assert confirmedResult.returncode == 0, confirmedResult.stderr
        assert shortResult.returncode == 0, shortResult.stderr
        assert confirmed.read_text(encoding="utf-8") == "applied\n"
        assert short.read_bytes() == confirmed.read_bytes()


def testExamplesRejectTheObsoleteApplyFlag(tmp_path: Path):
    """--yes names the replacement and does not write."""
    for index, command in enumerate(EXAMPLES):
        root = tmp_path / str(index)
        root.mkdir()
        target = root / "keep.txt"
        target.write_text("original\n", encoding="utf-8")
        result = _run(command, target, "--yes")
        assert result.returncode == 2
        assert OBSOLETE_YES_MESSAGE in result.stderr
        assert target.read_text(encoding="utf-8") == "original\n"


def testExampleScriptsDoNotTouchAScheduler():
    """The fixtures describe the contract. They do not edit a crontab."""
    for name in ("mutate.sh", "mutate.py", "mutate.php"):
        text = (DATA / name).read_text(encoding="utf-8")
        assert "crontab" not in text
        assert "systemctl" not in text
        assert "--yes is obsolete" in text
        assert "--confirm or -y" in text


def testManageProjectPreviewWritesNothing(tmp_path: Path):
    """create and update leave the tree unchanged without a confirm flag."""
    created = tmp_path / "sampleProject"
    manageProject.main(["create", "--project", str(created)])
    assert not created.exists()

    existing = tmp_path / "existingProject"
    existing.mkdir()
    (existing / "keep.txt").write_text("keep\n", encoding="utf-8")
    before = _files(existing)
    manageProject.main(["update", "--project", str(existing)])
    assert _files(existing) == before


def testManageProjectConfirmFlagsCreateTheSameTree(tmp_path: Path):
    """-y and --confirm install the same scaffold."""
    short = tmp_path / "short" / "sampleProject"
    long = tmp_path / "long" / "sampleProject"
    assert manageProject.main(["create", "--project", str(short), "-y"]) is None
    assert manageProject.main(["create", "--project", str(long), "--confirm"]) is None
    assert _files(short) == _files(long)
    assert (short / "keep.txt").exists() is False
    assert (short / "README.md").is_file()


def testObsoleteYesIsRejectedBeforeAWrite(tmp_path: Path, capsys, monkeypatch):
    """The old apply flag fails on each mutating CLI and names the replacement."""
    target = tmp_path / "sampleProject"
    with pytest.raises(SystemExit) as caught:
        manageProject.main(["create", "--project", str(target), "--yes"])
    assert caught.value.code == 2
    assert OBSOLETE_YES_MESSAGE in capsys.readouterr().err
    assert not target.exists()

    with pytest.raises(SystemExit) as caught:
        boardMain(["move", "012", "InProgress", "--yes"])
    assert caught.value.code == 2
    assert OBSOLETE_YES_MESSAGE in capsys.readouterr().err

    monkeypatch.setattr(sys, "argv", ["syncAgentInstructions.py", "--yes"])
    with pytest.raises(SystemExit) as caught:
        syncAgentInstructions.main()
    assert caught.value.code == 2
    assert OBSOLETE_YES_MESSAGE in capsys.readouterr().err


def testReadOnlyHelpDoesNotRequireConfirmation(capsys):
    """check runs without a confirm flag. Mutating help offers both flags."""
    with pytest.raises(SystemExit) as caught:
        manageProject.main(["check", "--help"])
    assert caught.value.code == 0
    checkHelp = capsys.readouterr().out
    assert "--confirm" not in checkHelp
    assert "-y" not in checkHelp

    with pytest.raises(SystemExit) as caught:
        manageProject.main(["update", "--help"])
    assert caught.value.code == 0
    updateHelp = capsys.readouterr().out
    assert "-y, --confirm" in updateHelp

    with pytest.raises(SystemExit) as caught:
        boardMain(["move", "--help"])
    assert caught.value.code == 0
    assert "-y, --confirm" in capsys.readouterr().out


def testScaffoldAndGuidesStateTheContract():
    """The generated entry point and the managed guides use the same flags."""
    assert '"-y", "--confirm"' in manageProject.PACKAGE_MAIN_CONTENT
    instructions = (ROOT / ".github" / "agent-instructions.md").read_text(
        encoding="utf-8"
    )
    assert "Either one alone applies the change" in instructions
    assert "Read-only commands do not ask" in instructions
    assert "saved source override" in instructions
    guide, _markers = managedContentBody(
        (ROOT / "documentation" / "howToRelease.md").read_text(encoding="utf-8")
    )
    assert "Either one alone applies the change" in guide
    assert "scheduler and" in guide
    assert "old invocation" in guide
    assert "new invocation" in guide
    assert "live crontab" in guide
    for forbidden in (
        "version.py",
        "myProjects",
        "organiseMyProjects",
        "Glawster",
        "release 0.5",
        "0.3",
        "0.4",
    ):
        assert forbidden not in guide


def testPhpExampleDoesNotOptThisRepositoryIntoFormatters():
    """The tracked PHP example is a fixture, not a project source."""
    assert languagesDetect(ROOT) == frozenset()
