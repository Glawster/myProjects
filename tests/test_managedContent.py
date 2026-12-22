import pytest

from organiseMyProjects.managedContent import managedBlockMergeText


def testManagedBlockAdoptsLegacyScalarSetting():
    existing = """[pytest]
testpaths = tests
pythonpath = .
python_files = test*.py
python_functions = test*
python_classes = Test*
addopts =
    -v
"""

    merged = managedBlockMergeText(
        existing,
        "python_files = test_[a-z]*.py",
        "#",
    )

    assert "python_files = test*.py" not in merged
    assert merged.count("python_files = test_[a-z]*.py") == 1
    assert "testpaths = tests" in merged
    assert "pythonpath = ." in merged
    assert "python_functions = test*" in merged
    assert "python_classes = Test*" in merged
    assert "-v" in merged


def testManagedBlockRemovesDuplicateOutsideExistingBlock():
    existing = """[pytest]
python_files = test*.py
# OMP-MANAGED-BEGIN
python_files = test_old*.py
# OMP-MANAGED-END
python_functions = test*
"""

    merged = managedBlockMergeText(
        existing,
        "python_files = test_[a-z]*.py",
        "#",
    )

    assert "python_files = test*.py" not in merged
    assert "python_files = test_old*.py" not in merged
    assert merged.count("python_files = test_[a-z]*.py") == 1
    assert "python_functions = test*" in merged


def testManagedJsonBlockAdoptsLegacySettings():
    existing = """{
   "editor.formatOnSave": true,
   "python.testing.pytestEnabled": false,
   "python.testing.unittestEnabled": true,
   "python.testing.nosetestsEnabled": true,
   "python.testing.pytestArgs": [
      "tests",
      "--legacy"
   ],
   "files.trimTrailingWhitespace": true
}
"""
    block = """   "python.testing.pytestEnabled": true,
   "python.testing.unittestEnabled": false,
   "python.testing.nosetestsEnabled": false,
   "python.testing.pytestArgs": [
      "tests",
      "--override-ini=python_files=test_[a-z]*.py"
   ]"""

    merged = managedBlockMergeText(
        existing,
        block,
        "//",
        jsonStyle=True,
    )

    assert merged.count('"python.testing.pytestEnabled"') == 1
    assert merged.count('"python.testing.unittestEnabled"') == 1
    assert merged.count('"python.testing.nosetestsEnabled"') == 1
    assert merged.count('"python.testing.pytestArgs"') == 1
    assert "--legacy" not in merged
    assert "--override-ini=python_files=test_[a-z]*.py" in merged
    assert '"editor.formatOnSave": true' in merged
    assert '"files.trimTrailingWhitespace": true' in merged


def testManagedJsonBlockRemovesDuplicatesOutsideExistingBlock():
    existing = """{
   "python.testing.pytestEnabled": false,
   // OMP-MANAGED-BEGIN
   "python.testing.pytestEnabled": false,
   "python.testing.pytestArgs": ["old"]
   // OMP-MANAGED-END
   "editor.wordWrap": "on"
}
"""
    block = """   "python.testing.pytestEnabled": true,
   "python.testing.pytestArgs": [
      "tests"
   ]"""

    merged = managedBlockMergeText(
        existing,
        block,
        "//",
        jsonStyle=True,
    )

    assert merged.count('"python.testing.pytestEnabled"') == 1
    assert merged.count('"python.testing.pytestArgs"') == 1
    assert '["old"]' not in merged
    assert '"editor.wordWrap": "on"' in merged


def testManagedBlockAdoptsExistingPreCommitHook():
    existing = """default_language_version:
  python: python3

repos:
  - repo: https://github.com/psf/black
    rev: 25.1.0
    hooks:
      - id: black

  - repo: local
    hooks:
      - id: gui-naming-linter
        name: GUI Naming Linter
        entry: runLinter
        language: python
        types: [python]
"""
    block = """  - repo: local
    hooks:
      - id: gui-naming-linter
        name: GUI Naming Linter
        entry: runLinter
        language: python
        types: [python]"""

    merged = managedBlockMergeText(existing, block, "#")

    assert merged.count("id: gui-naming-linter") == 1
    assert merged.count("repo: local") == 1
    assert "OMP-MANAGED-BEGIN" in merged
    assert "id: black" in merged
    assert "https://github.com/psf/black" in merged
    assert "hooks:" in merged
    assert merged.count("hooks:") == 2


def testManagedBlockAdoptsExistingDevRequirements():
    existing = "black\npytest\npre-commit\nruff\nmypy\n"
    block = "black\npytest\npre-commit\nruff"

    merged = managedBlockMergeText(existing, block, "#")

    assert merged.count("black") == 1
    assert merged.count("pytest") == 1
    assert merged.count("pre-commit") == 1
    assert merged.count("ruff") == 1
    assert "mypy" in merged
    assert "OMP-MANAGED-BEGIN" in merged


def testManagedBlockAdoptsVersionedDevRequirements():
    existing = "black==25.1.0\npytest>=8\nmypy\n"
    block = "black\npytest\npre-commit\nruff"

    merged = managedBlockMergeText(existing, block, "#")

    assert "black==25.1.0" not in merged
    assert "pytest>=8" not in merged
    assert merged.count("black") == 1
    assert merged.count("pytest") == 1
    assert "mypy" in merged


@pytest.mark.parametrize(
    "pin",
    [
        "python=3.12",
        "python=3.12.*",
        "python>=3.12,<3.14",
        "python==3.13.2",
        "python>=3.10",
    ],
)
@pytest.mark.parametrize("inManagedBlock", [False, True])
def testEnvironmentPythonPinPreserved(pin, inManagedBlock):
    dependency = "  - " + pin + "\n"
    if inManagedBlock:
        dependency = "  # OMP-MANAGED-BEGIN\n" + dependency + "  # OMP-MANAGED-END\n"
    existing = (
        "dependencies:\n" + dependency + "  - pip\n  - pip:\n      - python-package\n"
    )
    merged = managedBlockMergeText(existing, "  - python>=3.10", "#")
    assert merged.count("  - " + pin + "\n") == 1
    assert "python-package" in merged
    assert managedBlockMergeText(merged, "  - python>=3.10", "#") == merged


def testProjectPythonPinOverridesPreviousManagedDefault():
    existing = "dependencies:\n  - python=3.12 # project policy\n  # OMP-MANAGED-BEGIN\n  - python>=3.10\n  # OMP-MANAGED-END\n"
    merged = managedBlockMergeText(existing, "  - python>=3.10", "#")
    assert "python=3.12 # project policy" in merged
    assert "python>=3.10" not in merged


def testAmbiguousPythonPinsAreRejected():
    with pytest.raises(ValueError, match="multiple Python constraints"):
        managedBlockMergeText(
            "dependencies:\n  - python=3.12\n  - python=3.13\n", "  - python>=3.10", "#"
        )


def testUpdatePreservesInterpreterAndProjectDependencies(tmp_path):
    from organiseMyProjects.manageProject import updateProject

    environment = tmp_path / "environment.yml"
    environment.write_text("name: custom\ndependencies:\n  - python=3.12\n  - ffmpeg\n")
    original = environment.read_bytes()
    updateProject(tmp_path, dryRun=True)
    assert environment.read_bytes() == original
    updateProject(tmp_path)
    assert "python=3.12" in environment.read_text()
    assert "ffmpeg" in environment.read_text()
    first = environment.read_bytes(), environment.stat().st_mtime_ns
    updateProject(tmp_path)
    assert (environment.read_bytes(), environment.stat().st_mtime_ns) == first


@pytest.mark.parametrize(
    "indent,pin", [("    ", "python=3.12"), ("  ", '"python=3.12"')]
)
def testEnvironmentSequenceStylePreserved(indent, pin):
    existing = "dependencies:\n" + indent + "- " + pin + "\n" + indent + "- pip\n"
    merged = managedBlockMergeText(existing, "  - python>=3.10", "#")
    assert merged.count(pin) == 1
    assert "python>=3.10" not in merged
    assert managedBlockMergeText(merged, "  - python>=3.10", "#") == merged
