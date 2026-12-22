"""Migrate and update share role-aware, missing-only context seeding."""

import pytest

from organiseMyProjects.manageProject import migrateProject, updateProject


@pytest.mark.parametrize(
    "marker,role",
    [
        ("main.py", "standalone-application"),
        ("projectPackage/__main__.py", "standalone-application"),
        ("pyproject.toml", "packaged-cli"),
        ("library", "library"),
        ("Example.toc", "wow-addon"),
        ("index.php", "unknown"),
    ],
)
@pytest.mark.parametrize("first", ["migrate", "update"])
def testOnboardingRoleAndContext(tmp_path, marker, role, first):
    root = tmp_path / "projectPackage"
    root.mkdir()
    if marker == "library":
        (root / "pyproject.toml").write_text('[project]\nname="projectPackage"\n')
    else:
        path = root / marker
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            '[project.scripts]\nexample="example:main"\n'
            if marker == "pyproject.toml"
            else ""
        )
    action = migrateProject if first == "migrate" else updateProject
    before = {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}
    action(root, dryRun=True)
    assert before == {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}
    action(root)
    yaml = root / "project/project.yaml"
    assert f'role: "{role}"' in yaml.read_text()
    for relative in [
        "documentation/architecture.md",
        "project/roadmap.md",
        "project/currentIncrement.md",
        "project/requirements/requirementsIndex.md",
        "project/adr/adrIndex.md",
        ".github/additional-instructions.md",
    ]:
        assert (root / relative).is_file()
    migrateProject(root)
    updateProject(root)
    snapshot = {
        p: (p.read_bytes(), p.stat().st_mtime_ns)
        for p in root.rglob("*")
        if p.is_file()
    }
    migrateProject(root)
    updateProject(root)
    assert snapshot == {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in snapshot}
    if role == "wow-addon":
        assert not (root / "pyproject.toml").exists()
        assert not (root / "ompr").exists()


def testOnboardingPreservesOwnedContextAndExplicitRole(tmp_path):
    contents = {
        "project/project.yaml": 'role: "library" # explicit exception\nhosting: private\n',
        ".github/additional-instructions.md": "# Hosting\n\nRun PHP checks; retain legacy schema names.\n",
        "documentation/architecture.md": "# Architecture\n\nProject-owned architecture.\n",
    }
    (tmp_path / "main.py").write_text("")
    for relative, text in contents.items():
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    migrateProject(tmp_path)
    updateProject(tmp_path)
    for relative, text in contents.items():
        actual = (tmp_path / relative).read_text()
        assert actual == text or (
            relative.endswith("project.yaml")
            and actual == text + "localRuntime: false\n"
        )


def testRoleInferenceDoesNotLosePyprojectWhenSetupConfigExists(tmp_path):
    from organiseMyProjects.manageProject import _projectRoleDetect

    (tmp_path / "pyproject.toml").write_text('[project]\nname="example"\n')
    (tmp_path / "setup.cfg").write_text("[metadata]\nname=example\n")
    assert _projectRoleDetect(tmp_path) == "library"
