"""Language detection, formatter hooks and report-only checks."""

import subprocess
from pathlib import Path
from unittest.mock import patch

from myProjects.agentCheck import AgentCheckValidator
from myProjects.languageFormat import (
    formatApply,
    formatCheck,
    languageFindings,
    languageFormatEnsure,
    languagesDetect,
    phpSyntaxCheck,
    toolVersionRead,
)
from myProjects.managedSources import FORMAT_SOURCES, MANAGED_SOURCES
from myProjects.manageProject import PRECOMMIT_CONTENT, createProject, updateProject
from myProjects.projectConfig import environmentPath

ROOT = Path(__file__).resolve().parents[1]
PHP_MESSY = '<?php\n\n$values = array("x", "y");\n'
HTML_MESSY = "<p>Hello</p>\n\n\n<p>There</p>\n"


def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)


def _repo(tmp_path: Path, files: dict[str, str]) -> Path:
    root = tmp_path / "proj"
    root.mkdir()
    _git(root, "init")
    for relative, text in files.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    _git(root, "add", "-A")
    return root


def _snapshot(root: Path) -> dict[str, bytes]:
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in root.rglob("*")
        if path.is_file()
    }


def testFormatInventoryIsPackagedButNotUnconditional():
    """The wheel copy list includes the templates. Sync does not."""
    sources = [source for source, _target in FORMAT_SOURCES]
    assert sources == [
        "myProjects/format/php-cs-fixer.dist.php",
        "myProjects/format/jsbeautifyrc",
    ]
    for source in sources:
        assert (ROOT / source).is_file()
        assert source not in {item for item, _target in MANAGED_SOURCES}
    packaged = (ROOT / "setup.py").read_text(encoding="utf-8")
    manifest = (ROOT / "MANIFEST.in").read_text(encoding="utf-8")
    assert "FORMAT_SOURCES" in packaged
    assert "myProjects/format/php-cs-fixer.dist.php" in manifest
    assert "myProjects/format/jsbeautifyrc" in manifest
    implementation = (ROOT / "myProjects" / "languageFormat.py").read_text(
        encoding="utf-8"
    )
    assert "js-beautify@2.0.3" not in implementation
    assert "3.95" not in implementation
    assert languagesDetect(ROOT) == frozenset()
    assert languageFindings(ROOT) == []


def testPythonProjectGainsNoPhpOrNode(tmp_path: Path):
    """Create and update of a Python tree do not add PHP or Node files."""
    project = tmp_path / "sampleProject"
    with patch("myProjects.manageProject.subprocess.run"):
        createProject(str(project))
    precommit = (project / ".pre-commit-config.yaml").read_text(encoding="utf-8")
    assert precommit == PRECOMMIT_CONTENT
    assert "js-beautify" not in precommit
    assert "php-cs-fixer" not in precommit
    assert not (project / ".jsbeautifyrc").exists()
    assert not (project / ".php-cs-fixer.dist.php").exists()

    existing = _repo(tmp_path, {"notes.py": "value = 1\n"})
    updateProject(existing)
    assert not (existing / ".jsbeautifyrc").exists()
    assert not (existing / ".php-cs-fixer.dist.php").exists()
    deployed = (existing / ".pre-commit-config.yaml").read_text(encoding="utf-8")
    assert "html-beautify" not in deployed
    assert "php-cs-fixer" not in deployed
    dependencyFiles = [
        environmentPath(existing),
        existing / "requirements.txt",
        existing / "dev-requirements.txt",
    ]
    for path in dependencyFiles:
        text = path.read_text(encoding="utf-8")
        assert "php-cs-fixer" not in text
        assert "js-beautify" not in text
        assert "composer" not in text
    assert not (existing / ".git-blame-ignore-revs").exists()


def testIgnoredAndUntrackedSourcesDoNotOptIn(tmp_path: Path):
    root = _repo(
        tmp_path,
        {
            "vendor/old.php": "<?php\n",
            "cache/gen.php": "<?php\n",
            "generated/page.html": "<p>Hidden</p>\n",
        },
    )
    (root / "later.php").write_text("<?php\n", encoding="utf-8")
    assert languagesDetect(root) == frozenset()
    updateProject(root)
    assert not (root / ".php-cs-fixer.dist.php").exists()
    assert not (root / ".jsbeautifyrc").exists()


def testWowAddonGainsNeitherFormatter(tmp_path: Path):
    addon = tmp_path / "MyAddon"
    addon.mkdir()
    (addon / "MyAddon.toc").write_text("## Interface: 120001\n", encoding="utf-8")
    (addon / "index.html").write_text("<p>Hi</p>\n", encoding="utf-8")
    (addon / "page.php").write_text(PHP_MESSY, encoding="utf-8")
    _git(addon, "init")
    _git(addon, "add", "-A")
    updateProject(addon)
    assert not (addon / ".jsbeautifyrc").exists()
    assert not (addon / ".php-cs-fixer.dist.php").exists()
    precommit = addon / ".pre-commit-config.yaml"
    if precommit.is_file():
        text = precommit.read_text(encoding="utf-8")
        assert "html-beautify" not in text
        assert "php-cs-fixer" not in text
    assert languageFindings(addon) == []


def testMixedUpdateIsIdempotentAndKeepsProjectHooks(tmp_path: Path):
    """HTML is hooked before PHP. A project hook and a second update stay put."""
    root = _repo(
        tmp_path,
        {
            "page.html": HTML_MESSY,
            "template.php": "<?php\n<p>Hello</p>\n",
            "library.php": PHP_MESSY,
        },
    )
    (root / ".pre-commit-config.yaml").write_text(
        "repos:\n"
        "  - repo: local\n"
        "    hooks:\n"
        "      - id: my-hook\n"
        "        name: Mine\n"
        "        entry: true\n"
        "        language: system\n",
        encoding="utf-8",
    )
    (root / "README.md").write_text("# Mine\n", encoding="utf-8")
    beforePhp = (root / "library.php").read_bytes()

    updateProject(root)

    precommit = (root / ".pre-commit-config.yaml").read_text(encoding="utf-8")
    assert "id: my-hook" in precommit
    assert precommit.index("html-beautify") < precommit.index("php-cs-fixer")
    jsVersion = toolVersionRead("js-beautify")
    phpVersion = toolVersionRead("php-cs-fixer")
    assert jsVersion is not None and f"js-beautify@{jsVersion}" in precommit
    assert phpVersion is not None and f"revision {phpVersion}" in precommit
    phpConfig = (root / ".php-cs-fixer.dist.php").read_text(encoding="utf-8")
    assert "setRiskyAllowed(false)" in phpConfig
    assert "'@PSR12' => true" in phpConfig
    assert "'array_syntax' => ['syntax' => 'short']" in phpConfig
    assert "'no_unused_imports' => true" in phpConfig
    assert "'ordered_imports' => ['sort_algorithm' => 'alpha']" in phpConfig
    assert "'single_quote' => true" in phpConfig
    assert "'trailing_comma_in_multiline' => true" in phpConfig
    assert "vendor" in phpConfig
    assert "@PHP_TARGET_MIGRATION@" not in phpConfig
    assert (root / ".jsbeautifyrc").read_text(encoding="utf-8") == (
        ROOT / "myProjects" / "format" / "jsbeautifyrc"
    ).read_text(encoding="utf-8")
    assert (root / "README.md").read_text(encoding="utf-8") == "# Mine\n"
    assert (root / "library.php").read_bytes() == beforePhp
    assert not (root / ".git-blame-ignore-revs").exists()
    assert languageFindings(root) == []

    snapshot = _snapshot(root)
    updateProject(root)
    assert snapshot == _snapshot(root)


def testMigrateDeploysTheSameConfigs(tmp_path: Path):
    from myProjects.manageProject import migrateProject

    root = _repo(tmp_path, {"page.html": HTML_MESSY, "library.php": PHP_MESSY})
    migrateProject(root)
    assert (root / ".jsbeautifyrc").is_file()
    assert (root / ".php-cs-fixer.dist.php").is_file()
    text = (root / ".pre-commit-config.yaml").read_text(encoding="utf-8")
    assert text.index("html-beautify") < text.index("php-cs-fixer")


def testReportOnlyDoesNotWriteAndASecondPassConverges(tmp_path: Path):
    cache = ROOT / ".php-cs-fixer.cache"
    if cache.exists():
        cache.unlink()
    root = _repo(tmp_path, {"page.html": HTML_MESSY, "library.php": PHP_MESSY})
    languageFormatEnsure(root)
    original = _snapshot(root)
    noted = formatCheck(root)
    assert _snapshot(root) == original
    assert "page.html" in noted or "library.php" in noted

    changed = formatApply(root)
    assert changed
    assert "Hello" in (root / "page.html").read_text(encoding="utf-8")
    assert "There" in (root / "page.html").read_text(encoding="utf-8")
    formatted = (root / "library.php").read_text(encoding="utf-8")
    assert "array(" not in formatted
    assert "\t" not in formatted
    assert phpSyntaxCheck(root) == []

    stable = _snapshot(root)
    assert formatApply(root) == []
    assert _snapshot(root) == stable
    assert formatCheck(root) == []
    assert _snapshot(root) == stable
    assert not cache.exists()
    assert not (root / ".php-cs-fixer.cache").exists()


def testMissingToolsAreReportedAndDoNotWrite(tmp_path: Path, monkeypatch):
    root = _repo(tmp_path, {"page.html": HTML_MESSY, "library.php": PHP_MESSY})
    before = _snapshot(root)
    monkeypatch.setattr("myProjects.languageFormat.toolResolve", lambda _name: None)
    messages = [item[1] for item in languageFindings(root)]
    assert any("js-beautify is not installed" in message for message in messages)
    assert any("php-cs-fixer is not installed" in message for message in messages)
    assert any("php is not installed" in message for message in messages)
    assert formatCheck(root) == []
    assert phpSyntaxCheck(root) == []
    updateProject(root)
    assert (root / "library.php").read_bytes() == before["library.php"]
    assert (root / "page.html").read_bytes() == before["page.html"]
    precommit = (root / ".pre-commit-config.yaml").read_text(encoding="utf-8")
    assert "html-beautify" not in precommit
    assert "php-cs-fixer" not in precommit
    report = AgentCheckValidator(root).runAll()
    assert any(finding.ruleId == "LANG-001" for finding in report.failures)
    assert (root / "library.php").read_bytes() == before["library.php"]


def testDryRunLeavesSourcesUntouched(tmp_path: Path):
    root = _repo(tmp_path, {"page.html": HTML_MESSY, "library.php": PHP_MESSY})
    before = _snapshot(root)
    updateProject(root, dryRun=True)
    assert _snapshot(root) == before
    assert not (root / ".jsbeautifyrc").exists()
