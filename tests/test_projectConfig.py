"""Configuration agreement and real scaffold pytest acceptance."""

import subprocess
import sys

import pytest

from organiseMyProjects.manageProject import createProject, updateProject
from organiseMyProjects.projectConfig import (
    blackTargetEnsure,
    configRead,
    configurationFindings,
    environmentPath,
    pythonConstraintCompatible,
)


def testScaffoldHasOnePytestAuthorityAndCoverage(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "organiseMyProjects.manageProject.subprocess.run",
        lambda *a, **k: subprocess.CompletedProcess(a[0], 0, stdout=""),
    )
    project = tmp_path / "example"
    createProject(project)
    config = configRead(project)
    assert "pytest" not in config["tool"]
    assert "pytest-cov" in config["project"]["optional-dependencies"]["dev"]
    assert "black==26.10.1" in config["project"]["optional-dependencies"]["dev"]
    assert not configurationFindings(project)
    updateProject(project)
    assert not (project / "environment.yml").exists()
    assert "pytest-cov" in (project / "dev-requirements.txt").read_text()


def testRealScaffoldPytestCoverage(tmp_path, monkeypatch):
    # Restore the real process boundary after creation to avoid pre-commit install.
    with monkeypatch.context() as patch:
        patch.setattr(
            "organiseMyProjects.manageProject.subprocess.run",
            lambda *a, **k: subprocess.CompletedProcess(a[0], 0, stdout=""),
        )
        createProject(tmp_path / "example")
    project = tmp_path / "example"
    (project / "tests/test_example.py").write_text(
        "from example.globalVars import applicationTitleGet\n\ndef testExample():\n    assert applicationTitleGet() == 'Application'\n"
    )
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "--cov=example", "--cov-report=term"],
        cwd=project,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "1 passed" in result.stdout
    assert "ignoring pytest config" not in result.stdout + result.stderr
    assert "TOTAL" in result.stdout


def testConfigurationDiagnosticsAndPreservation(tmp_path):
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nname="sample"\nrequires-python=">=3.11"\n[tool.pytest.ini_options]\ntestpaths=["tests"]\n'
    )
    (tmp_path / "pytest.ini").write_text("[pytest]\n")
    (tmp_path / "environment.yml").write_text(
        "dependencies:\n  - python>=3.10\n  - pip:\n      - -e .[dev]\n"
    )
    findings = configurationFindings(tmp_path)
    assert {rule for rule, *_ in findings} == {
        "CFG-002",
        "CFG-003",
        "ENV-002",
        "ENV-003",
    }
    assert next(item for item in findings if item[0] == "ENV-002")[1]
    assert all("pyproject.toml" in message for _, _, message, _ in findings)


def testNamedEnvironmentWinsWithoutRemovingLegacy(tmp_path):
    named = tmp_path / f"{tmp_path.name}Environment.yml"
    named.write_text("name: selected\ndependencies:\n  - python=3.12\n")
    legacy = tmp_path / "environment.yml"
    legacy.write_text("name: legacy\ndependencies:\n  - python=3.11\n")
    (tmp_path / "pyproject.toml").write_text('[project]\nname="sample"\n')
    assert environmentPath(tmp_path) == named
    updateProject(tmp_path)
    assert "python=3.12" in named.read_text()
    assert legacy.read_text() == "name: legacy\ndependencies:\n  - python=3.11\n"
    assert "ENV-001" in {item[0] for item in configurationFindings(tmp_path)}


def testExistingPyprojectPytestDoesNotGainIni(tmp_path):
    (tmp_path / "pyproject.toml").write_text(
        '[tool.pytest.ini_options]\npython_files=["test_[a-z]*.py"]\n'
    )
    updateProject(tmp_path)
    assert not (tmp_path / "pytest.ini").exists()


def testBlackTargetAddsOnlyMissingSetting(tmp_path):
    from organiseMyProjects.manageProject import logger

    path = tmp_path / "pyproject.toml"
    original = '[project]\nrequires-python=">=3.12"\n[tool.black]\nline-length=88\n[tool.ruff]\n'
    path.write_text(original)
    blackTargetEnsure(tmp_path, True, logger)
    assert path.read_text() == original
    blackTargetEnsure(tmp_path, False, logger)
    assert configRead(tmp_path)["tool"]["black"] == {
        "line-length": 88,
        "target-version": ["py312"],
    }
    first = path.read_bytes(), path.stat().st_mtime_ns
    blackTargetEnsure(tmp_path, False, logger)
    assert (path.read_bytes(), path.stat().st_mtime_ns) == first


def testBlackMismatchDiagnostic(tmp_path):
    (tmp_path / "pyproject.toml").write_text(
        '[project.optional-dependencies]\ndev=["black==26.1.0"]\n'
    )
    (tmp_path / "environment.yml").write_text("dependencies:\n  - python>=3.10\n")
    (tmp_path / ".pre-commit-config.yaml").write_text(
        "repos:\n  - repo: https://github.com/psf/black\n    rev: 25.1.0\n"
    )
    assert "ENV-004" in {item[0] for item in configurationFindings(tmp_path)}


@pytest.mark.parametrize(
    "pin,requires,expected",
    [
        (">=3.10", ">=3.11", False),
        ("=3.12", ">=3.11", True),
        ("=3.12", ">=3.12.1", False),
        ("=3.12", ">=3.10,<3.13", True),
        ("=3.12", ">=3.10,<=3.12", False),
        (">=3.12,<3.14", ">=3.11,<3.14", True),
        (">=3.12", ">3.12", False),
        (">3.12", ">=3.12", True),
        ("==3.12.1", ">=3.12.1", True),
        (">=3.12.0", ">=3.12", True),
        ("=3.12.*", ">=3.10", True),
        ("unknown", ">=3.10", False),
    ],
)
def testPythonConstraintCompatibility(pin, requires, expected):
    assert pythonConstraintCompatible(pin, requires) is expected


@pytest.mark.parametrize(
    "content",
    [
        "dependencies:\n",
        "name: example\n",
        "dependencies:\n    - pip\n    - pip:\n        - python-package\n",
    ],
)
def testMissingInterpreterIsNotInventedByCheck(content):
    from organiseMyProjects.projectConfig import environmentPythonRead

    assert environmentPythonRead(content) is None


@pytest.mark.parametrize(
    "pin,requires,expected",
    [
        (">=3.10,>3.10,<3.14,<=3.14", ">3.10,<3.15", True),
        (">=3.10,<3.14,<3.14", ">=3.10,<3.14", True),
        (">=3.14,<3.12", ">=3.10", False),
        ("=3.12", "~=3.10", False),
    ],
)
def testPythonConstraintBoundaryIntersection(pin, requires, expected):
    assert pythonConstraintCompatible(pin, requires) is expected


def testMalformedMetadataFailsCheckAndIsNeverRewritten(tmp_path):
    from organiseMyProjects.manageProject import logger

    path = tmp_path / "pyproject.toml"
    path.write_text("[broken\n")
    before = path.read_bytes(), path.stat().st_mtime_ns
    assert configurationFindings(tmp_path)[0][:2] == ("CFG-001", True)
    blackTargetEnsure(tmp_path, False, logger)
    assert (path.read_bytes(), path.stat().st_mtime_ns) == before


def testInlineBlackTableRequiresOwnerReview(tmp_path):
    from organiseMyProjects.manageProject import logger

    path = tmp_path / "pyproject.toml"
    path.write_text("[tool]\nblack={line-length=88}\n")
    before = path.read_bytes(), path.stat().st_mtime_ns
    blackTargetEnsure(tmp_path, False, logger)
    assert (path.read_bytes(), path.stat().st_mtime_ns) == before
    assert "CFG-003" in {item[0] for item in configurationFindings(tmp_path)}


def testMissingEnvironmentDoesNotInventConsistencyFindings(tmp_path):
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nname="example"\n[tool.black]\ntarget-version=["py310"]\n'
    )
    assert configurationFindings(tmp_path) == []
