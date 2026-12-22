"""Shared documentation predicates for update reminders and readiness checks."""

from pathlib import Path

from organiseMyProjects import wowAddon


def commandsDocumented(root: Path, repositoryRoot: Path) -> bool:
    """Apply DOC-003's command-discovery policy without producing diagnostics."""
    commands = ("pytest", "python -m unittest", "pytest tests")
    if wowAddon.isWowAddon(root):
        commands += ("pre-commit run", "luacheck")
    paths = (
        root / "README.md",
        repositoryRoot / ".github/additional-instructions.md",
        root / "documentation/developer.md",
    )
    for path in paths:
        try:
            if any(command in path.read_text(encoding="utf-8") for command in commands):
                return True
        except OSError:
            continue
    return False


def _markdownLinks(text: str, definitions: str = "") -> list[str]:
    """Read inline and reference Markdown links, ignoring fenced examples."""
    import re

    text = re.sub(r"(?ms)^```.*?^```[^\n]*", "", text)
    links = re.findall(r"\[[^\]]*\]\(\s*<?([^\s)>]+)>?(?:\s+[^)]*)?\)", text)
    references = {
        key.casefold(): target
        for key, target in re.findall(
            r"(?m)^\s*\[([^\]]+)\]:\s*<?([^\s>]+)>?", definitions
        )
    }
    for label, key in re.findall(r"\[([^\]]+)\]\[([^\]]*)\]", text):
        target = references.get((key or label).casefold())
        if target:
            links.append(target)
    return links


def _linkPath(root: Path, parent: Path, link: str) -> Path | None:
    """Resolve only local links within this project's documentation boundary."""
    from urllib.parse import unquote, urlsplit

    parsed = urlsplit(link)
    if parsed.scheme or parsed.netloc or not parsed.path:
        return None
    path = (parent / unquote(parsed.path)).resolve()
    return path if path.is_relative_to(root / "documentation") else None


def documentationFindings(
    root: Path, repositoryRoot: Path
) -> list[tuple[str, str, Path]]:
    """Find missing guide navigation and unfinished project instructions.

    A near-top Documentation section starts among the first three H2 sections
    and within 80 lines. Managed guides alone can use an explicitly linked
    *Index.md page or a reasoned OMPR-DOC-EXCLUDE comment in that section.
    """
    import re

    from organiseMyProjects.managedSources import MANAGED_SOURCES

    findings = []
    readme = root / "README.md"
    text = readme.read_text(encoding="utf-8") if readme.is_file() else ""
    # Example headings and links in code fences are not README navigation.
    text = re.sub(
        r"(?ms)^```.*?^```[^\n]*", lambda match: "\n" * match[0].count("\n"), text
    )
    headings = list(re.finditer(r"(?m)^##[ \t]+([^\n]+)", text))
    heading = next(
        (h for h in headings if h[1].strip().casefold() == "documentation"), None
    )
    if (
        heading is None
        or headings.index(heading) > 2
        or text[: heading.start()].count("\n") >= 80
    ):
        findings.append(
            (
                "DOC-006",
                "README.md needs a near-top Documentation section (first three H2 sections and first 80 lines)",
                readme,
            )
        )
    section = ""
    if heading is not None:
        following = headings[headings.index(heading) + 1 :]
        section = text[heading.end() : following[0].start() if following else len(text)]
    linked = {
        path
        for link in _markdownLinks(section, text)
        if (path := _linkPath(root, root, link)) is not None
    }
    managed = {
        root / target
        for _, target in MANAGED_SOURCES
        if target.startswith("documentation/")
    }
    covered = set(linked)
    for path in linked:
        if path.name.endswith("Index.md") and path.is_file() and not path.is_symlink():
            indexText = path.read_text(encoding="utf-8")
            covered.update(
                target
                for link in _markdownLinks(indexText, indexText)
                if (target := _linkPath(root, path.parent, link)) in managed
            )
    for relative, reason in re.findall(
        r"<!--\s*OMPR-DOC-EXCLUDE:\s*(\S+)\s*\|\s*(.+?)\s*-->", section
    ):
        path = _linkPath(root, root, relative)
        if reason.strip() and path in managed:
            covered.add(path)
    for guide in sorted((root / "documentation").rglob("*.md")):
        if guide.is_file() and not guide.is_symlink() and guide not in covered:
            findings.append(
                (
                    "DOC-007",
                    f"Guide {guide.relative_to(root).as_posix()} is not linked from README.md's Documentation section",
                    guide,
                )
            )
    instructions = repositoryRoot / ".github/additional-instructions.md"
    if instructions.is_file():
        content = instructions.read_text(encoding="utf-8")
        placeholders = (
            "Record the project's purpose, conventions and layout exceptions here.",
            "Document the actual build and test commands for this repository here.",
        )
        if any(placeholder in content for placeholder in placeholders):
            findings.append(
                (
                    "DOC-008",
                    "Project instructions retain scaffold placeholders; document the actual project context and verification commands",
                    instructions,
                )
            )
    return findings
