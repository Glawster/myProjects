"""The former organiseMyProjects name must stay an alias, never a second copy."""

import json
import os
import subprocess
import sys
import sysconfig
from pathlib import Path

import pytest

import syncAgentInstructions
from myProjects.managedContent import managedContentBody
from myProjects.manageProject import _projectIsCanonicalOmp
from myProjects.runtimeDeployment import runtimeManaged

REPO_ROOT = Path(__file__).resolve().parents[1]
PURELIB = sysconfig.get_path("purelib")


def _pythonRun(*arguments: str, cwd: Path) -> subprocess.CompletedProcess[str]:
    """Use a fresh interpreter, because aliasing depends on import order.

    ``-S`` skips site.py, so an older editable install of the former name
    cannot shadow the alias under test. The checkout and the environment's
    third-party libraries stay on ``PYTHONPATH``.
    """
    return subprocess.run(
        [sys.executable, "-S", *arguments],
        cwd=cwd,
        env={
            **os.environ,
            "PYTHONPATH": os.pathsep.join((str(REPO_ROOT), PURELIB)),
            "PYTHONNOUSERSITE": "1",
            "HOME": str(cwd),
        },
        capture_output=True,
        text=True,
    )


@pytest.mark.parametrize("first", ["organiseMyProjects", "myProjects"])
def testFormerImportsShareModules(tmp_path, first):
    result = _pythonRun(
        "-c",
        f"import {first}.logUtils\n"
        "import importlib, importlib.resources as resources, sys\n"
        "for name in ('', '.logUtils', '.runLinter', '.ui', '.qt', '.ui.styleUtils'):\n"
        "    try:\n"
        "        new = importlib.import_module('myProjects' + name)\n"
        "    except ImportError:\n"
        "        continue\n"
        "    old = importlib.import_module('organiseMyProjects' + name)\n"
        "    assert old is new, name\n"
        "    assert new.__spec__.name == 'myProjects' + name, new.__spec__\n"
        "from organiseMyProjects.logUtils import getLogger, setApplication\n"
        "from organiseMyProjects import runLinter\n"
        "assert (resources.files('organiseMyProjects') / 'logUtils.sh').is_file()\n"
        "try:\n"
        "    import organiseMyProjects.absent\n"
        "except ModuleNotFoundError:\n"
        "    print('aliased')\n",
        cwd=tmp_path,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "aliased"


def testFormerCommandRuns(tmp_path):
    result = _pythonRun(
        "-m", "organiseMyProjects.agentSessions", "--version", cwd=tmp_path
    )
    assert result.returncode == 0, result.stderr


def testFormerEditableInstallStillImports(tmp_path):
    """Editable installs made before the rename map only the former package name."""
    location = REPO_ROOT / "organiseMyProjects" / "__init__.py"
    result = subprocess.run(
        [
            sys.executable,
            "-S",
            "-c",
            "import sys\n"
            f"sys.path.append({PURELIB!r})\n"
            "import importlib.util as util\n"
            f"location = {str(location)!r}\n"
            "class Finder:\n"
            "    def find_spec(self, name, path=None, target=None):\n"
            "        if name == 'organiseMyProjects':\n"
            "            return util.spec_from_file_location(name, location)\n"
            "sys.meta_path.append(Finder())\n"
            "assert util.find_spec('myProjects') is None\n"
            "from organiseMyProjects.version import VERSION\n"
            "print(sys.modules['myProjects'].__file__)",
        ],
        cwd=tmp_path,
        env={
            "HOME": str(tmp_path),
            "PATH": os.environ["PATH"],
            "PYTHONNOUSERSITE": "1",
        },
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert Path(result.stdout.strip()) == REPO_ROOT / "myProjects" / "__init__.py"


def testFormerShellHelperLocated(tmp_path):
    """Consumer scripts find the directory without importing, then source or copy it."""
    result = _pythonRun(
        "-c",
        "import importlib.util as util\n"
        "spec = util.find_spec('organiseMyProjects')\n"
        "print(next(iter(spec.submodule_search_locations)))",
        cwd=tmp_path,
    )
    assert result.returncode == 0, result.stderr
    helper = Path(result.stdout.strip()) / "logUtils.sh"
    assert helper.read_text() == (REPO_ROOT / "myProjects" / "logUtils.sh").read_text()
    assert not helper.is_symlink()


def testFormerMarkersRecognised():
    marker = "<!-- deployed from Glawster/organiseMyProjects release 0.5 -- x -->\n"
    assert managedContentBody(marker + "body\n") == ("body\n", 1)
    assert runtimeManaged(
        "# OMPR-RUNTIME-MANAGED source=organiseMyProjects/logUtils.py version=0.9\n"
    )


def testFormerCheckoutIsCanonical(tmp_path):
    package = tmp_path / "organiseMyProjects"
    package.mkdir()
    (package / "manageProject.py").write_text("")
    (tmp_path / "syncAgentInstructions.py").write_text("")
    (tmp_path / "pyproject.toml").write_text('name = "organiseMyProjects"\n')
    assert _projectIsCanonicalOmp(tmp_path)


def testFormerTokenIsFallback(tmp_path, monkeypatch):
    current, former = tmp_path / "current.json", tmp_path / "former.json"
    monkeypatch.setattr(syncAgentInstructions, "CONFIG_PATH", current)
    monkeypatch.setattr(syncAgentInstructions, "LEGACY_CONFIG_PATH", former)
    former.write_text(json.dumps({"githubToken": "former"}))
    assert syncAgentInstructions.configLoadToken(current) == "former"
    current.write_text(json.dumps({"githubToken": "current"}))
    assert syncAgentInstructions.configLoadToken(current) == "current"
