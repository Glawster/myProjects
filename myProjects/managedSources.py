"""Canonical inventory of managed guidance shared by packaging and deployment."""

from pathlib import Path

# (Canonical source, consumer path). Runtime and theme copies have their own
# ownership and opt-in rules; this inventory covers unconditional guidance.
MANAGED_SOURCES = (
    ("documentation/runtimeDeployment.md", "documentation/runtimeDeployment.md"),
    (".github/AGENTS.md", "AGENTS.md"),
    (".github/agent-instructions.md", ".github/agent-instructions.md"),
    (".github/copilot-instructions.md", ".github/copilot-instructions.md"),
    (".github/CLAUDE.md", "CLAUDE.md"),
    ("documentation/repositoryLayout.md", "documentation/repositoryLayout.md"),
    (
        "documentation/requirementsManagement.md",
        "documentation/requirementsManagement.md",
    ),
    ("documentation/testingProcess.md", "documentation/testingProcess.md"),
    ("documentation/howToRelease.md", "documentation/howToRelease.md"),
    (
        "documentation/agentImplementationWorkflow.md",
        "documentation/agentImplementationWorkflow.md",
    ),
    ("documentation/tuiStyling.md", "documentation/tuiStyling.md"),
    ("documentation/linter.md", "documentation/linter.md"),
    ("documentation/legacyIdentifiers.md", "documentation/legacyIdentifiers.md"),
    (
        "documentation/listEditingInteraction.md",
        "documentation/listEditingInteraction.md",
    ),
    ("documentation/wowAddon.md", "documentation/wowAddon.md"),
)

# Formatter templates are packaged for conditional deployment. They are not
# part of MANAGED_SOURCES, so a Python project or a remote sync does not
# receive them merely by existing.
FORMAT_SOURCES = (
    (
        "myProjects/format/php-cs-fixer.dist.php",
        ".php-cs-fixer.dist.php",
    ),
    ("myProjects/format/jsbeautifyrc", ".jsbeautifyrc"),
)

ADDON_ONLY = "documentation/wowAddon.md"
ADDON_EXCLUDED = frozenset(
    (
        "documentation/tuiStyling.md",
        "documentation/linter.md",
        "documentation/listEditingInteraction.md",
    )
)


def sourcePath(relativePath: str) -> Path:
    """Resolve a managed resource from the installed package or source checkout."""
    packageRoot = Path(__file__).resolve().parent
    packagedRoot = packageRoot / "_managed"
    checkoutRoot = packageRoot.parent
    # Only use repository files in a source checkout, never arbitrary files
    # beside an installed package in site-packages.
    root = packagedRoot
    if not packagedRoot.is_dir() and (checkoutRoot / "pyproject.toml").is_file():
        root = checkoutRoot
    path = root / relativePath
    if not path.is_file():
        raise FileNotFoundError(f"managed guidance resource missing: {path}")
    return path


def sourceApplies(targetPath: str, role: str) -> bool:
    """Return whether a guidance file applies to a repository role."""
    if targetPath == ADDON_ONLY:
        return role == "wow-addon"
    return role != "wow-addon" or targetPath not in ADDON_EXCLUDED


def sourcesForRole(role: str = "") -> list[tuple[Path, Path]]:
    """Return the authoritative source/target paths for a role."""
    return [
        (sourcePath(source), Path(target))
        for source, target in MANAGED_SOURCES
        if sourceApplies(target, role)
    ]
