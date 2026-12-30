"""PHP and HTML formatting for repositories that already contain those files.

Python stays on Black and Ruff. A Python-only project and a WoW addon gain
neither PHP nor Node tooling. Hook versions are read from the installed
tools. Check reports a missing tool and does not install it or edit sources.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from myProjects.managedContent import MARKER_PREFIXES, PYTHON_DEPLOYMENT_COMMENT
from myProjects.managedSources import FORMAT_SOURCES, sourcePath

_SKIP_DIRS = frozenset(
    {
        ".cache",
        ".git",
        ".phpunit.cache",
        "__pycache__",
        "cache",
        "generated",
        "node_modules",
        "test-results",
        "vendor",
    }
)
_HTML_SUFFIXES = {".html", ".htm"}
# The CLI safety example is a fixture. It is not a source this repository formats.
_FIXTURE_PATHS = ("tests/data/cliSafety/mutate.php",)
_VERSION_RE = re.compile(r"(\d+\.\d+\.\d+)")
_PHP_OPEN_RE = re.compile(r"<\?(?:php|=)?")
_HTML_TAG_RE = re.compile(r"<[a-zA-Z!/]")


def languagesDetect(root: Path) -> frozenset[str]:
    """Return formatter tokens for tracked sources outside caches.

    ``php`` is a tracked PHP file. ``html`` is a tracked HTML file.
    ``php-template`` is a PHP file that also contains markup. The HTML
    formatter runs on HTML files and those templates. PHP CS Fixer runs
    afterwards. The packaged templates under ``myProjects/format`` are not
    project sources.
    """
    found: set[str] = set()
    for relative in trackedPaths(root):
        suffix = Path(relative).suffix.casefold()
        if suffix in _HTML_SUFFIXES:
            found.add("html")
            continue
        if suffix != ".php":
            continue
        found.add("php")
        if _phpIsTemplate(root / relative):
            found.add("php-template")
    return frozenset(found)


def trackedPaths(root: Path) -> list[str]:
    """Return repo-relative files, preferring ``git ls-files`` in a checkout.

    A linked worktree stores ``.git`` as a file that points at the main
    repository. That checkout still has a tracked file list.
    """
    root = root.resolve()
    if not root.is_dir():
        return []
    if (root / ".git").exists():
        result = subprocess.run(
            ["git", "ls-files", "-z"],
            cwd=root,
            capture_output=True,
            check=False,
        )
        if result.returncode == 0:
            paths = [
                item.decode("utf-8")
                for item in result.stdout.split(b"\0")
                if item and not _pathIgnored(item.decode("utf-8"))
            ]
            return sorted(paths)
    found = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [name for name in dirnames if name not in _SKIP_DIRS]
        for name in filenames:
            path = Path(dirpath) / name
            relative = path.relative_to(root).as_posix()
            if not _pathIgnored(relative):
                found.append(relative)
    return sorted(found)


def toolResolve(name: str) -> str | None:
    """Return an executable for a formatter, without installing one."""
    found = shutil.which(name)
    if found:
        return found
    if name == "php-cs-fixer":
        candidate = Path.home() / ".config" / "composer" / "vendor" / "bin" / name
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate)
    if name == "js-beautify":
        return shutil.which("html-beautify")
    return None


def toolVersionRead(name: str) -> str | None:
    """Return the installed ``major.minor.patch`` version, or None."""
    program = toolResolve(name)
    if program is None:
        return None
    if name == "js-beautify" and program.endswith("html-beautify"):
        direct = shutil.which("js-beautify")
        program = direct or program
    result = subprocess.run(
        [program, "--version"],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        return None
    match = _VERSION_RE.search(result.stdout or result.stderr)
    return match.group(1) if match else None


def languageFindings(root: Path) -> list[tuple[str, str, Path]]:
    """LANG-001 for a missing formatter. This does not write or install."""
    from myProjects.wowAddon import isWowAddon

    if isWowAddon(root):
        return []
    detected = languagesDetect(root)
    findings = []
    if _needsHtml(detected) and toolResolve("js-beautify") is None:
        findings.append(
            (
                "LANG-001",
                "js-beautify is not installed. Install js-beautify, then run "
                "manageProject update so the HTML hook can record its version. "
                "Check does not install tools or edit sources.",
                root / ".jsbeautifyrc",
            )
        )
    if "php" in detected and toolResolve("php") is None:
        findings.append(
            (
                "LANG-001",
                "php is not installed. Install PHP so syntax checks can run. "
                "Check does not install tools or edit sources.",
                root / ".php-cs-fixer.dist.php",
            )
        )
    if "php" in detected and toolResolve("php-cs-fixer") is None:
        findings.append(
            (
                "LANG-001",
                "php-cs-fixer is not installed. Install PHP CS Fixer, then run "
                "manageProject update so the PHP hook can record its version. "
                "Check does not install tools or edit sources.",
                root / ".php-cs-fixer.dist.php",
            )
        )
    return findings


def preCommitBlockBuild(root: Path) -> str:
    """Return the managed pre-commit block, HTML hook before PHP."""
    from myProjects.manageProject import PRECOMMIT_MANAGED_BLOCK

    parts = [PRECOMMIT_MANAGED_BLOCK]
    detected = languagesDetect(root)
    if _needsHtml(detected):
        version = toolVersionRead("js-beautify")
        if version:
            parts.append(_htmlHook(version, _htmlTypes(detected)))
    if "php" in detected:
        version = toolVersionRead("php-cs-fixer")
        if version:
            parts.append(_phpHook(version))
    return "\n".join(parts)


def preCommitContentBuild(root: Path) -> str:
    """Return a new pre-commit file whose managed block matches the tree."""
    from myProjects.manageProject import PRECOMMIT_CONTENT, PRECOMMIT_MANAGED_BLOCK

    return PRECOMMIT_CONTENT.replace(
        PRECOMMIT_MANAGED_BLOCK, preCommitBlockBuild(root), 1
    )


def languageFormatEnsure(root: Path, dryRun: bool = False) -> None:
    """Deploy the applicable configs and hooks. A WoW addon is left alone."""
    from myProjects.wowAddon import isWowAddon

    if isWowAddon(root):
        return
    detected = languagesDetect(root)
    if "php" in detected:
        _configDeploy(root, ".php-cs-fixer.dist.php", _phpConfig(), dryRun)
    if _needsHtml(detected):
        _configDeploy(root, ".jsbeautifyrc", _htmlConfig(), dryRun)
    if not detected:
        return
    _hooksMerge(root, dryRun)


def formatCheck(root: Path) -> list[str]:
    """Report files a formatter would change. Sources are not written."""
    notes = []
    before = _treeSnapshot(root)
    if _needsHtml(languagesDetect(root)) and toolResolve("html-beautify"):
        for relative in _htmlTargets(root):
            if _htmlDiffers(root, relative):
                notes.append(relative)
    fixer = toolResolve("php-cs-fixer")
    if "php" in languagesDetect(root) and fixer:
        for relative in _phpTargets(root):
            if _phpWouldChange(root, fixer, relative):
                notes.append(relative)
    if _treeSnapshot(root) != before:
        raise RuntimeError("format check wrote a source file")
    return notes


def formatApply(root: Path) -> list[str]:
    """Format HTML templates, then PHP. Return the paths whose bytes changed."""
    before = _treeSnapshot(root)
    beautify = toolResolve("html-beautify")
    if _needsHtml(languagesDetect(root)) and beautify:
        paths = [str(root / relative) for relative in _htmlTargets(root)]
        if paths:
            subprocess.run(
                [
                    beautify,
                    "--config",
                    str(root / ".jsbeautifyrc"),
                    "--replace",
                    *paths,
                ],
                cwd=root,
                check=False,
                capture_output=True,
                text=True,
            )
    fixer = toolResolve("php-cs-fixer")
    if (
        "php" in languagesDetect(root)
        and fixer
        and (root / ".php-cs-fixer.dist.php").is_file()
    ):
        paths = [str(root / relative) for relative in _phpTargets(root)]
        if paths:
            subprocess.run(
                [
                    fixer,
                    "fix",
                    f"--config={root / '.php-cs-fixer.dist.php'}",
                    "--path-mode=intersection",
                    "--using-cache=no",
                    *paths,
                ],
                cwd=root,
                check=False,
                capture_output=True,
                text=True,
            )
    after = _treeSnapshot(root)
    return sorted(path for path in after if after[path] != before.get(path))


def phpSyntaxCheck(root: Path) -> list[str]:
    """Return ``php -l`` failures. Skip the check when PHP is not installed."""
    php = toolResolve("php")
    if php is None or "php" not in languagesDetect(root):
        return []
    errors = []
    for relative in _phpTargets(root):
        result = subprocess.run(
            [php, "-l", str(root / relative)],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode != 0:
            errors.append((result.stderr or result.stdout).strip())
    return errors


def _pathIgnored(relative: str) -> bool:
    # The files in FORMAT_SOURCES are the templates this package ships. They
    # are not a consumer project's PHP or HTML sources.
    if relative in {source for source, _target in FORMAT_SOURCES}:
        return True
    if relative in _FIXTURE_PATHS:
        return True
    return any(part in _SKIP_DIRS for part in Path(relative).parts)


def _phpIsTemplate(path: Path) -> bool:
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return False
    return _HTML_TAG_RE.search(_PHP_OPEN_RE.sub("", text)) is not None


def _needsHtml(detected: frozenset[str]) -> bool:
    return "html" in detected or "php-template" in detected


def _htmlTypes(detected: frozenset[str]) -> list[str]:
    types = []
    if "html" in detected:
        types.append("html")
    if "php-template" in detected:
        types.append("php")
    return types


def _htmlHook(version: str, types: list[str]) -> str:
    """Select HTML files or PHP templates.

    Pre-commit ``types`` matches a file only when it has every listed type.
    ``types: [html, php]`` therefore matches nothing. One type stays on
    ``types``. Two types use ``types_or``.
    """
    if len(types) == 1:
        selector = f"types: [{types[0]}]"
    else:
        selector = "types_or: [" + ", ".join(types) + "]"
    return f"""  - repo: local
    hooks:
      - id: html-beautify
        name: html-beautify
        entry: html-beautify --config .jsbeautifyrc --replace
        language: node
        additional_dependencies: ["js-beautify@{version}"]
        {selector}"""


def _phpHook(version: str) -> str:
    return f"""  - repo: local
    hooks:
      # revision {version} read from php-cs-fixer --version
      - id: php-cs-fixer
        name: PHP CS Fixer
        entry: sh -c 'fixer="$(command -v php-cs-fixer || echo "$HOME/.config/composer/vendor/bin/php-cs-fixer")"; exec "$fixer" fix --config=.php-cs-fixer.dist.php --path-mode=intersection "$@"' --
        language: system
        types: [php]"""


def _phpConfig() -> str:
    """Fill the migration set and keep the deployment marker inside PHP.

    A ``#`` comment before ``<?php`` is written to the response when another
    PHP file includes this config. The marker therefore follows the open tag.
    """
    source = _formatSource("myProjects/format/php-cs-fixer.dist.php")
    text = source.read_text(encoding="utf-8").replace(
        "@PHP_TARGET_MIGRATION@", _migrationSet()
    )
    if text.startswith("<?php\n"):
        return "<?php\n" + PYTHON_DEPLOYMENT_COMMENT + text[len("<?php\n") :]
    return PYTHON_DEPLOYMENT_COMMENT + text


def _htmlConfig() -> str:
    """Return the HTML formatter config with a deployment marker.

    ``html-beautify`` parses the file as JSON, so the marker is a string
    value rather than a comment. The formatter ignores the unknown key.
    """
    settings = json.loads(
        _formatSource("myProjects/format/jsbeautifyrc").read_text(encoding="utf-8")
    )
    marked = {"_managed": PYTHON_DEPLOYMENT_COMMENT.strip(), **settings}
    return json.dumps(marked, indent=2) + "\n"


def _formatSource(relative: str) -> Path:
    for source, _target in FORMAT_SOURCES:
        if source == relative:
            return sourcePath(source)
    raise FileNotFoundError(relative)


def _migrationSet() -> str:
    """Return the migration set this PHP and PHP CS Fixer both accept."""
    php = toolResolve("php")
    if php is None:
        return "@PHP80Migration"
    result = subprocess.run(
        [php, "-r", "echo PHP_MAJOR_VERSION, '.', PHP_MINOR_VERSION;"],
        capture_output=True,
        text=True,
        check=False,
    )
    match = re.fullmatch(r"(\d+)\.(\d+)", (result.stdout or "").strip())
    if result.returncode != 0 or match is None:
        return "@PHP80Migration"
    major, minor = match.group(1), match.group(2)
    modern = f"@PHP{major}x{minor}Migration"
    legacy = f"@PHP{major}{minor}Migration"
    fixer = toolResolve("php-cs-fixer")
    if fixer and _setKnown(fixer, modern):
        return modern
    return legacy


def _setKnown(fixer: str, name: str) -> bool:
    result = subprocess.run(
        [fixer, "describe", name],
        capture_output=True,
        text=True,
        check=False,
    )
    return result.returncode == 0 and "DEPRECATED" not in result.stdout[:400]


def _carriesMarker(text: str) -> bool:
    """Return whether text contains a deployment or sync marker.

    The PHP config places the marker after ``<?php``. A leading-only check
    would treat that managed copy as a project override.
    """
    return any(prefix in text for prefix in MARKER_PREFIXES)


def _configDeploy(root: Path, name: str, text: str, dryRun: bool) -> None:
    """Install a formatter config unless the project already owns that file.

    A missing file becomes the managed copy. A file that carries a deployment
    marker is refreshed when its body changes. A file with no marker is a
    project override and is left unchanged.
    """
    from myProjects.manageProject import _textFileUpdate, ownershipPolicy

    destination = root / name
    if destination.is_file():
        try:
            current = destination.read_text(encoding="utf-8")
        except OSError:
            current = ""
        if not _carriesMarker(current):
            return
    ownershipPolicy(name)
    _textFileUpdate(destination, text, dryRun)


def _hooksMerge(root: Path, dryRun: bool) -> None:
    from myProjects.manageProject import _managedBlockMerge, ownershipPolicy

    ownershipPolicy(".pre-commit-config.yaml")
    _managedBlockMerge(
        root / ".pre-commit-config.yaml",
        preCommitContentBuild(root),
        preCommitBlockBuild(root),
        "#",
        dryRun,
    )


def _htmlTargets(root: Path) -> list[str]:
    targets = []
    for relative in trackedPaths(root):
        suffix = Path(relative).suffix.casefold()
        if suffix in _HTML_SUFFIXES or (
            suffix == ".php" and _phpIsTemplate(root / relative)
        ):
            targets.append(relative)
    return targets


def _phpTargets(root: Path) -> list[str]:
    return [
        relative
        for relative in trackedPaths(root)
        if Path(relative).suffix.casefold() == ".php"
    ]


def _treeSnapshot(root: Path) -> dict[str, bytes]:
    snap = {}
    for relative in trackedPaths(root):
        path = root / relative
        if path.is_file():
            snap[relative] = path.read_bytes()
    return snap


def _htmlDiffers(root: Path, relative: str) -> bool:
    beautify = toolResolve("html-beautify")
    if beautify is None:
        return False
    original = (root / relative).read_bytes()
    result = subprocess.run(
        [beautify, "--config", str(root / ".jsbeautifyrc"), str(root / relative)],
        cwd=root,
        capture_output=True,
        check=False,
    )
    return result.returncode == 0 and result.stdout != original


def _phpWouldChange(root: Path, fixer: str, relative: str) -> bool:
    config = root / ".php-cs-fixer.dist.php"
    if not config.is_file():
        return False
    result = subprocess.run(
        [
            fixer,
            "fix",
            f"--config={config}",
            "--path-mode=intersection",
            "--dry-run",
            "--diff",
            "--using-cache=no",
            str(root / relative),
        ],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    # 0 is already formatted. 8 means dry-run found a difference.
    if result.returncode not in (0, 8):
        return False
    return result.returncode == 8
