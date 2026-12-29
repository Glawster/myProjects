"""Regression tests for the Bash logging helpers."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

LOG_UTILS = Path(__file__).parents[1] / "myProjects" / "logUtils.sh"


def _runShell(logDir: Path, dryRun: bool, calls: str) -> list[str]:
    """Source logUtils.sh, execute calls, and return semantic messages."""
    dryRunValue = "1" if dryRun else ""
    script = f"""
source "{LOG_UTILS}"
setApplication testLogUtils "{logDir}"
dryRun="{dryRunValue}"
{calls}
"""
    result = subprocess.run(
        ["bash", "-c", script],
        check=True,
        capture_output=True,
        text=True,
    )
    outputLines = result.stdout.splitlines()[1:]
    pattern = re.compile(
        r"^\[\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\] " r"\[INFO\] testLogUtils (.*)$"
    )
    matches = [pattern.fullmatch(line) for line in outputLines]
    assert all(matches), outputLines
    return [match.group(1) for match in matches if match is not None]


def testLogLineUsesAlignedLevelAndExtensionlessSource(tmp_path):
    """Emit the common timestamp, aligned level, source and message shape."""
    messages = _runShell(tmp_path, False, 'log_info "message"')
    assert messages == ["...message"]


def testProgressMethodsMarkDryRunAndUseAlternateMessages(tmp_path):
    messages = _runShell(
        tmp_path,
        True,
        """
log_doing "processing" "would process"
log_action "copy file" "would copy file"
log_done "processed" "processing simulated"
""",
    )

    assert messages == [
        "[] would process...",
        "...[] would copy file",
        "...[] processing simulated",
    ]


def testProgressMethodsRemainBackwardCompatible(tmp_path):
    messages = _runShell(
        tmp_path,
        False,
        """
log_doing "processing"
log_action "copy file"
log_done "processed"
""",
    )

    assert messages == ["processing...", "...copy file", "...processed"]


def testRunStartWritesPlainMarkerWithoutLogging(tmp_path):
    """The Bash run marker matches Python, preserves history and bypasses _log."""
    result = subprocess.run(
        [
            "bash",
            "-c",
            "\n".join(
                [
                    "set -euo pipefail",
                    'source "$1"',
                    'setApplication runTest "$2" > /dev/null',
                    'printf "previous run\\n" > "$logFile"',
                    "_log() { return 97; }",
                    "_log_to_file() { return 98; }",
                    "runStart",
                    "runStart",
                ]
            ),
            "bash",
            str(LOG_UTILS),
            str(tmp_path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    expected = ("\n>" + "-" * 80 + "<\n\n") * 2
    assert result.stdout == expected
    assert result.stderr == ""
    assert next(tmp_path.glob("*.log")).read_text() == "previous run\n" + expected


def testRunStartRequiresApplicationContext():
    result = subprocess.run(
        [
            "bash",
            "-c",
            'source "$1"; thisApplication=""; runStart',
            "bash",
            str(LOG_UTILS),
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    assert result.stdout == ""
    assert "Call setApplication first" in result.stderr


def testLineWritesPlainSeparatorWithoutLogging(tmp_path):
    result = subprocess.run(
        [
            "bash",
            "-c",
            "\n".join(
                [
                    "set -euo pipefail",
                    'source "$1"',
                    'setApplication lineTest "$2" > /dev/null',
                    'printf "previous entry\\n" > "$logFile"',
                    "_log() { return 97; }",
                    "_log_to_file() { return 98; }",
                    "line",
                    "line",
                ]
            ),
            "bash",
            str(LOG_UTILS),
            str(tmp_path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    expected = ("-" * 80 + "\n") * 2
    assert result.stdout == expected
    assert result.stderr == ""
    assert next(tmp_path.glob("*.log")).read_text() == "previous entry\n" + expected


INSTRUCTIONS = Path(__file__).parents[1] / ".github" / "agent-instructions.md"


def _bashBlock(marker: str) -> str:
    """Return the guidance fence that contains marker."""
    text = INSTRUCTIONS.read_text(encoding="utf-8")
    blocks = re.findall(r"``` bash\n(.*?)```", text, flags=re.DOTALL)
    matches = [block for block in blocks if marker in block]
    assert len(matches) == 1, marker
    return matches[0]


def _decoyPython(directory: Path) -> Path:
    """Install a PATH python that fails if the guidance calls it."""
    directory.mkdir()
    decoy = directory / "python"
    decoy.write_text(
        "#!/bin/sh\necho 'PATH python invoked' >&2\nexit 99\n", encoding="utf-8"
    )
    decoy.chmod(0o755)
    return decoy


def _standIn(path: Path) -> None:
    """Write an interpreter stand-in controlled by STANDIN_MODE and STANDIN_ROOT."""
    path.write_text(
        "\n".join(
            [
                "#!/bin/sh",
                'case "${STANDIN_MODE:-path}" in',
                "fail) exit 1 ;;",
                '*) printf "%s\\n" "$STANDIN_ROOT" ;;',
                "esac",
                "",
            ]
        ),
        encoding="utf-8",
    )
    path.chmod(0o755)


def _cleanEnv(home: Path, **extra: str) -> dict[str, str]:
    """Return a shell environment with no Conda activation."""
    env = {
        "PATH": "/usr/bin:/bin",
        "HOME": str(home),
        "TMPDIR": "/tmp",
    }
    env.update(extra)
    return env


def _runGuidance(
    body: str, cwd: Path, env: dict[str, str]
) -> subprocess.CompletedProcess[str]:
    """Run a guidance snippet under the required Bash fail-fast options."""
    return subprocess.run(
        ["bash", "-c", "set -euo pipefail\n" + body],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
    )


def testStandaloneSourcesWithExplicitInterpreter(tmp_path):
    """Criterion 1: another directory and no active Conda environment still source."""
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    decoyDir = tmp_path / "decoy"
    _decoyPython(decoyDir)
    body = _bashBlock("Standalone form.") + 'log_info "standalone sourced"\n'
    result = _runGuidance(
        body,
        elsewhere,
        _cleanEnv(
            tmp_path / "home",
            PATH=f"{decoyDir}:/usr/bin:/bin",
            OMPR_PYTHON=sys.executable,
        ),
    )

    assert result.returncode == 0, result.stderr
    assert "standalone sourced" in result.stdout
    assert result.stderr == ""


def testStandaloneSourcesFromStandInInterpreter(tmp_path):
    """The snippet uses the interpreter it was given and the path that interpreter prints."""
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    package = tmp_path / "package"
    package.mkdir()
    (package / "logUtils.sh").write_text(
        LOG_UTILS.read_text(encoding="utf-8"), encoding="utf-8"
    )
    standin = tmp_path / "standin"
    _standIn(standin)
    decoyDir = tmp_path / "decoy"
    _decoyPython(decoyDir)
    body = _bashBlock("Standalone form.") + 'log_info "stand-in sourced"\n'
    result = _runGuidance(
        body,
        elsewhere,
        _cleanEnv(
            tmp_path / "home",
            PATH=f"{decoyDir}:/usr/bin:/bin",
            OMPR_PYTHON=str(standin),
            STANDIN_ROOT=str(package),
        ),
    )

    assert result.returncode == 0, result.stderr
    assert "stand-in sourced" in result.stdout
    assert "PATH python invoked" not in result.stderr


def testMissingInterpreterPrintsOneNamedLine(tmp_path):
    """Criterion 2: a missing interpreter exits non-zero and names that dependency."""
    body = _bashBlock("Standalone form.")
    decoyDir = tmp_path / "decoy"
    _decoyPython(decoyDir)
    result = _runGuidance(
        body,
        tmp_path,
        _cleanEnv(tmp_path / "home", PATH=f"{decoyDir}:/usr/bin:/bin"),
    )

    assert result.returncode != 0
    assert result.stdout == ""
    assert result.stderr.splitlines() == [
        "missing OMPR interpreter: set OMPR_PYTHON to a Python with "
        "myProjects installed"
    ]


def testMissingPackagePrintsOneNamedLine(tmp_path):
    """Criterion 2: an interpreter without the package names that dependency."""
    standin = tmp_path / "standin"
    _standIn(standin)
    body = _bashBlock("Standalone form.")
    result = _runGuidance(
        body,
        tmp_path,
        _cleanEnv(
            tmp_path / "home",
            OMPR_PYTHON=str(standin),
            STANDIN_MODE="fail",
        ),
    )

    assert result.returncode != 0
    assert result.stderr.splitlines() == [
        "missing OMPR package: myProjects is not installed for " f"{standin}"
    ]


def testMissingLogUtilsFilePrintsOneNamedLine(tmp_path):
    """Criterion 2: a package directory without logUtils.sh names that file."""
    standin = tmp_path / "standin"
    _standIn(standin)
    empty = tmp_path / "empty-package"
    empty.mkdir()
    body = _bashBlock("Standalone form.")
    result = _runGuidance(
        body,
        tmp_path,
        _cleanEnv(
            tmp_path / "home",
            OMPR_PYTHON=str(standin),
            STANDIN_ROOT=str(empty),
        ),
    )

    assert result.returncode != 0
    assert result.stderr.splitlines() == [f"missing OMPR file: {empty}/logUtils.sh"]


def testProjectFormSourcesDeployedRuntime(tmp_path):
    """Criterion 3: an opted-in project still sources ompr/logUtils.sh."""
    root = tmp_path / "project"
    runtime = root / "ompr"
    runtime.mkdir(parents=True)
    (runtime / "logUtils.sh").write_text(
        LOG_UTILS.read_text(encoding="utf-8"), encoding="utf-8"
    )
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    body = _bashBlock("Project form.") + 'log_info "project sourced"\n'
    result = _runGuidance(
        body,
        elsewhere,
        _cleanEnv(tmp_path / "home", applicationRoot=str(root)),
    )

    assert result.returncode == 0, result.stderr
    assert "project sourced" in result.stdout


def testProjectFormNamesMissingRuntime(tmp_path):
    """A project script without applicationRoot names the local runtime."""
    body = _bashBlock("Project form.")
    missingRoot = tmp_path / "missing-project"
    unsetResult = _runGuidance(body, tmp_path, _cleanEnv(tmp_path / "home"))
    missingFile = _runGuidance(
        body,
        tmp_path,
        _cleanEnv(tmp_path / "home", applicationRoot=str(missingRoot)),
    )

    assert unsetResult.returncode != 0
    assert unsetResult.stderr.splitlines() == [
        "missing OMPR local runtime: set applicationRoot"
    ]
    assert missingFile.returncode != 0
    assert missingFile.stderr.splitlines() == [
        f"missing OMPR file: {missingRoot}/ompr/logUtils.sh"
    ]


def testBashGuidanceNamesFormsAndRejectsStubLogging():
    """Criterion 4: the logging section distinguishes the forms and the fallback rule."""
    text = INSTRUCTIONS.read_text(encoding="utf-8")
    bash = text.split("#### Bash Logging (logUtils.sh)", 1)[1].split("#### ", 1)[0]
    fallback = text.split("#### No fallback logging", 1)[1].split("#### ", 1)[0]
    standalone = _bashBlock("Standalone form.")
    project = _bashBlock("Project form.")

    assert "OMPR_PYTHON" in bash
    assert "${applicationRoot}/ompr/logUtils.sh" in bash
    assert "importlib.resources" in bash
    assert "2>/dev/null" in bash
    assert "log_*" in bash
    assert "Bash" in fallback
    assert "2>/dev/null" in fallback
    assert "log_*" in fallback
    assert "2>/dev/null" not in standalone
    assert "2>/dev/null" not in project
    assert 'source "${runtimeRoot}/logUtils.sh"' in standalone
    assert 'source "${applicationRoot}/ompr/logUtils.sh"' in project
