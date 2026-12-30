"""Package discovery must ignore a leftover build tree."""

from pathlib import Path

from setuptools.discovery import FlatLayoutPackageFinder

ROOT = Path(__file__).resolve().parents[1]


def testFinderIgnoresStaleBuildPackages(tmp_path: Path):
    """A nested build/lib tree is not a second copy of a package."""
    project = tmp_path / "proj"
    (project / "myProjects").mkdir(parents=True)
    (project / "myProjects" / "__init__.py").write_text("", encoding="utf-8")
    (project / "myProjects" / "ui").mkdir()
    (project / "myProjects" / "ui" / "__init__.py").write_text("", encoding="utf-8")
    (project / "organiseMyProjects").mkdir()
    (project / "organiseMyProjects" / "__init__.py").write_text("", encoding="utf-8")
    nested = project / "build" / "lib" / "organiseMyProjects"
    nested.mkdir(parents=True)
    (nested / "__init__.py").write_text("STALE = True\n", encoding="utf-8")
    (nested / "old.py").write_text("x = 1\n", encoding="utf-8")
    deeper = project / "build" / "lib" / "build" / "lib" / "myProjects"
    deeper.mkdir(parents=True)
    (deeper / "__init__.py").write_text("STALE = True\n", encoding="utf-8")

    found = FlatLayoutPackageFinder.find(
        where=str(project),
        include=["myProjects*", "organiseMyProjects*"],
        exclude=["tests", "tests.*", "build", "build.*"],
    )
    assert set(found) == {"myProjects", "myProjects.ui", "organiseMyProjects"}


def testDiscoveryConfigNamesTheAliasAndTheBuildTree():
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert 'include = ["myProjects*", "organiseMyProjects*"]' in pyproject
    assert '"build"' in pyproject
    assert '"build.*"' in pyproject
    setup = (ROOT / "setup.py").read_text(encoding="utf-8")
    assert "def cleanStaleBuild" in setup
    assert setup.index("cleanStaleBuild()") < setup.index("setup(")
    run = setup.split("def run(self):", 1)[1]
    assert run.index("cleanStaleBuild()") < run.index("super().run()")
    manifest = (ROOT / "MANIFEST.in").read_text(encoding="utf-8")
    assert "include organiseMyProjects/__init__.py" in manifest
    assert "include organiseMyProjects/logUtils.sh" in manifest
