import argparse
import ast
import importlib.util
import json
import re
import shutil
import stat as statModule
import subprocess
import sys
from pathlib import Path

from myProjects import wowAddon
from myProjects.cliConfirm import obsoleteYesReject
from myProjects.documentationCheck import commandsDocumented
from myProjects.logUtils import getLogger, line, runStart, setApplication
from myProjects.managedContent import (
    POLICY_MANAGED_BLOCK_MERGE,
    POLICY_MANAGED_OVERWRITE,
    POLICY_PROJECT_OWNED_MISSING_ONLY,
    managedBlockMergeText,
    managedContentBody,
    managedContentBuild,
)
from myProjects.managedSources import sourcesForRole
from myProjects.projectConfig import (
    blackTargetEnsure,
    configRead,
    environmentPath,
)
from myProjects.requirementLayout import layoutMigrate, legacyIndexFind
from myProjects.requirementNaming import requirementNamesCorrect
from myProjects.requirementsPromptIndex import promptIndexEnsure
from myProjects.runtimeDeployment import (
    runtimeFiles,
    runtimeMigrationReport,
)
from myProjects.runtimePreference import runtimeReconcile
from myProjects.version import VERSION


class _ImportSafeLogger:
    """Swallow semantic logs until the CLI entry point configures logging."""

    def doing(self, *args, **kwargs):
        return None

    def done(self, *args, **kwargs):
        return None

    def info(self, *args, **kwargs):
        return None

    def value(self, *args, **kwargs):
        return None

    def action(self, *args, **kwargs):
        return None

    def error(self, *args, **kwargs):
        return None

    def warning(self, *args, **kwargs):
        return None


# Importing this module must not create log files (requirement 001).
logger = _ImportSafeLogger()

# text templates used when creating or updating projects
GITIGNORE_CONTENT = "__pycache__/\nlogs/\n*.log\n*.pyc\noutput/\n"
REQUIREMENTS_CONTENT = (
    "# OMP-MANAGED-BEGIN\n"
    "# Production dependencies belong to the project. OMP does not add any.\n"
    "# OMP-MANAGED-END\n"
)
DEV_REQUIREMENTS_CONTENT = (
    "# OMP-MANAGED-BEGIN\n"
    "black==26.10.1\n"
    "pytest\n"
    "pytest-cov\n"
    "pre-commit\n"
    "ruff\n"
    "# OMP-MANAGED-END\n"
)
REQUIREMENTS_MANAGED_BLOCK = (
    "# Production dependencies belong to the project. OMP does not add any."
)
DEV_REQUIREMENTS_MANAGED_BLOCK = "black==26.10.1\npytest\npytest-cov\npre-commit\nruff"
PACKAGE_MAIN_CONTENT = """from pathlib import Path

from myProjects.logUtils import getLogger, line, runStart, setApplication

thisApplication = Path(__file__).resolve().parent.name
setApplication(thisApplication)

logger = getLogger(includeConsole=False)

try:
    from .ui.mainMenu import mainMenu as tkinterMainMenu
except ModuleNotFoundError as exc:
    if exc.name is None or not str(exc.name).endswith(".ui"):
        raise
    tkinterMainMenu = None

try:
    from .qt.mainMenu import mainMenu as qtMainMenu
except ModuleNotFoundError as exc:
    if exc.name is None or (
        not str(exc.name).endswith(".qt") and exc.name != "PySide6"
    ):
        raise
    qtMainMenu = None


def main():
    global logger

    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("-y", "--confirm", action="store_true")
    args = parser.parse_args()

    dryRun = not args.confirm

    logger = getLogger(
        includeConsole=True,
        dryRun=dryRun,
    )

    runStart()
    logger.doing("main")
    line()
    if tkinterMainMenu is not None:
        tkinterMainMenu()
    elif qtMainMenu is not None:
        qtMainMenu()
    else:
        logger.info("no ui scaffold installed")
    line()
    logger.done("main")


if __name__ == "__main__":
    main()
"""
MAIN_PY_CONTENT = PACKAGE_MAIN_CONTENT

PRECOMMIT_CONTENT = """default_language_version:
  python: python3

repos:
  - repo: https://github.com/psf/black
    rev: 26.10.1
    hooks:
      - id: black

  # OMP-MANAGED-BEGIN
  - repo: local
    hooks:
      - id: gui-naming-linter
        name: GUI Naming Linter
        entry: runLinter
        language: python
        types: [python]
  # OMP-MANAGED-END
"""
PRECOMMIT_MANAGED_BLOCK = """  - repo: local
    hooks:
      - id: gui-naming-linter
        name: GUI Naming Linter
        entry: runLinter
        language: python
        types: [python]"""

PYTEST_INI_CONTENT = """[pytest]
testpaths = tests
# OMP-MANAGED-BEGIN
python_files = test_[a-z]*.py
# OMP-MANAGED-END
python_functions = test*
python_classes = Test*
addopts = 
    -v
    --tb=short
    --strict-markers
    --disable-warnings
filterwarnings = 
    ignore::DeprecationWarning
    ignore::PendingDeprecationWarning
"""
PYTEST_MANAGED_BLOCK = "python_files = test_[a-z]*.py"

ENVIRONMENT_CONTENT = """name: application
channels:
  - conda-forge
dependencies:
  # OMP-MANAGED-BEGIN
  - python>=3.10
  # OMP-MANAGED-END
  - pip
  - pip:
      - -e .[dev]
"""
ENVIRONMENT_MANAGED_BLOCK = "  - python>=3.10"


def _packageNameFor(projectName: str | Path) -> str:
    """Return the root Python package name for a project path or name."""
    return Path(projectName).name


def _environmentFileName(packageName: str) -> str:
    """Return the camelCase Conda environment filename for a package."""
    return f"{packageName}Environment.yml"


def _environmentContentBuild(packageName: str) -> str:
    """Return a project-specific Conda environment with editable install."""
    return f"""name: {packageName}
channels:
  - conda-forge
dependencies:
  # OMP-MANAGED-BEGIN
  - python>=3.10
  # OMP-MANAGED-END
  - pip
  - pip:
      - -e .[dev]
"""


def _pyprojectContentBuild(
    projectName: str,
    includeUi: bool = False,
    includeQt: bool = False,
    localRuntime: bool = False,
) -> str:
    """Return project-neutral Python package and tool metadata."""
    packageName = _packageNameFor(projectName)
    packages = [packageName] + (["ompr"] if localRuntime else [])
    dependencies = "[]" if localRuntime else '["myProjects"]'
    packageData = (
        '\n[tool.setuptools.package-data]\nompr = ["*.sh"]\n' if localRuntime else ""
    )
    if includeUi:
        packages.append(f"{packageName}.ui")
    if includeQt:
        packages.append(f"{packageName}.qt")
    packageList = ", ".join(f'"{name}"' for name in packages)
    scripts = ""
    if includeUi or includeQt:
        scripts = f"""
[project.scripts]
{packageName} = "{packageName}.__main__:main"
"""
    return f"""[build-system]
requires = ["setuptools>=68", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "{packageName}"
version = "0.1.0"
requires-python = ">=3.10"
dependencies = {dependencies}

[project.optional-dependencies]
dev = ["black==26.10.1", "pre-commit", "pytest", "pytest-cov", "ruff"]
{scripts}
[tool.setuptools]
packages = [{packageList}]

{packageData}

[tool.black]
target-version = ["py310"]

[tool.ruff]
target-version = "py310"

[tool.ruff.lint]
select = ["E4", "E7", "E9", "F", "I"]

"""


VSCODE_SETTINGS_CONTENT = """{
   // OMP-MANAGED-BEGIN
   "python.testing.pytestEnabled": true,
   "python.testing.unittestEnabled": false,
   "python.testing.nosetestsEnabled": false,
   "python.testing.pytestArgs": [
      "tests",
      "--override-ini=python_files=test_[a-z]*.py"
   ]
   // OMP-MANAGED-END
}
"""
VSCODE_MANAGED_BLOCK = """   "python.testing.pytestEnabled": true,
   "python.testing.unittestEnabled": false,
   "python.testing.nosetestsEnabled": false,
   "python.testing.pytestArgs": [
      "tests",
      "--override-ini=python_files=test_[a-z]*.py"
   ]"""

ARCHITECTURE_CONTENT = """# Architecture

## Overview

<!-- Describe the system architecture and its main responsibilities. -->

## Components

<!-- Describe the major components and their responsibilities. -->

## Dependencies and Data Flow

<!-- Describe important dependencies and how data flows through the system. -->

## Architectural Decisions

See `project/adr/` for significant architectural decisions.
"""

CURRENT_INCREMENT_CONTENT = """# Current Development Increment

## Increment

<!-- Identifier and concise name of the active increment, or None when idle. -->

## Status

Idle
<!-- Options: Active, Idle, Blocked, InReview -->

## Requirement

<!-- Governing requirement path, or None. -->

## Objective

<!-- Short description of the capability currently being delivered. -->

## Scope

<!-- Work included in the current increment. -->

## Verification

<!-- Keep only acceptance and verification still required, for example:
- [ ] Focused tests
- [ ] Full suite
- [ ] Manual acceptance
-->

## Next

<!-- Immediate next action or known next increment. Replace completed-increment
history when a new increment starts; Git retains delivery history. -->
"""

LEGACY_IDENTIFIERS_CONTENT = """# Legacy identifiers

Each exception is one third-level heading. The heading text is the persisted
identifier. Under it, record the interfaces that still use it, the migration
requirement or ADR, and the condition for deleting the exception. Onboarding
leaves this file in place once it exists.

## Entries
"""

ADDITIONAL_INSTRUCTIONS_CONTENT = """# Project-specific instructions

## Project context

Record the project's purpose, conventions and layout exceptions here.

## Verification

Document the actual build and test commands for this repository here.
"""


def _onboardingReadmeBuild(basePath: Path) -> str:
    """Build a language-neutral introduction using only deployed guide links."""
    links = [
        f"- [{path.stem}]({path.as_posix()})"
        for source, path in sourcesForRole(_projectRoleDetect(basePath))
        if path.parts[0] == "documentation" and source.exists()
    ]
    return (
        f"# {basePath.resolve().name}\n\n"
        "Add a description of this project and its setup instructions.\n\n"
        "## Documentation\n\n"
        + "\n".join(links)
        + "\n- [Architecture](documentation/architecture.md)\n"
        + "- [Project instructions](.github/additional-instructions.md)\n"
        "- [Current increment](project/currentIncrement.md)\n"
    )


def _onboardingScaffoldEnsure(basePath: Path, dryRun: bool) -> None:
    """Seed required project-owned context without replacing local content."""
    for relative, content in (
        (".github/additional-instructions.md", ADDITIONAL_INSTRUCTIONS_CONTENT),
        ("README.md", _onboardingReadmeBuild(basePath)),
        ("project/currentIncrement.md", CURRENT_INCREMENT_CONTENT),
        ("project/legacyIdentifiers.md", LEGACY_IDENTIFIERS_CONTENT),
    ):
        ownershipPolicy(relative)
        _createTextFileIfMissing(basePath / relative, content, dryRun)
    # Reuse check's repository boundary and command predicate. The owner only
    # needs a reminder while DOC-003 would still be reported.
    from myProjects.agentCheck import AgentCheckValidator

    repositoryRoot = AgentCheckValidator(basePath).repositoryRoot
    if not commandsDocumented(basePath, repositoryRoot):
        logger.info(
            "project action required: document your actual setup and test commands in "
            "the root readme or .github/additional-instructions.md; "
            "update preserves this project-owned content"
        )


PROJECT_YAML_CONTENT = """name: "project"
description: "Project description"
version: "0.1.0"
runtime: "python3.12"
role: "library"
"""

ROADMAP_CONTENT = """# Project Roadmap

## Current Milestone

- Milestone 1: Initial core functionality.

## Future Milestones

- Milestone 2: Enhancements and integrations.
"""

REQUIREMENT_TEMPLATE_CONTENT = """# DDD: Requirement title

## Status

ToDo

## Outcome

As a <user or system>, I need <capability> so that <measurable benefit>.

## Context

Describe the current problem and relevant constraints.

## Scope

- Behaviour included in this requirement.

## Out of scope

- Closely related behaviour deliberately excluded.

## Acceptance criteria

1. Given <starting condition>, when <action>, then <observable result>.

## Dependencies and decisions

- None.

## Verification

- Planned tests or review evidence.

## Change history

- YYYY-MM-DD: created — reason or source.
"""

REQUIREMENTS_INDEX_CONTENT = """# Requirements

Next available number: 001

## Requirement index

| Req ID | Requirement | Description | Status | Agent Prompt | Architecture Decisions |
| --- | --- | --- | --- | --- | --- |
"""

ADR_TEMPLATE_CONTENT = """# ADR-DDD: Decision title

## Status

Proposed
<!-- Options: Proposed, Accepted, Rejected, Deprecated, Superseded -->

## Context

Describe the context and problem statement that requires a decision.

## Decision Drivers

- Key consideration 1
- Key consideration 2

## Considered Options

1. Option 1
2. Option 2

## Decision Outcome

Chosen option because rationale.

### Consequences

- Positive: Benefit of choice.
- Negative: Trade-off or limitation.
"""

ADR_INDEX_CONTENT = """# Architecture Decision Records

Next available number: 001

## Decision index

| ADR ID | Decision | Status | Date |
| --- | --- | --- | --- |
"""


def _readmeContentBuild(projectName: str, localRuntime: bool = False) -> str:
    packageName = _packageNameFor(projectName)
    runtimeModule = "ompr" if localRuntime else "myProjects"
    runtimeDescription = (
        "Logging uses the deployed `ompr.logUtils`; applications do not need OMPR installed.\n"
        "The managed `ompr/` package is reserved for myProjects runtime helpers."
        if localRuntime
        else "Logging uses the installed `myProjects.logUtils` dependency.\n"
        "Local runtime deployment is disabled; enable it explicitly with `--runtime`."
    )
    return f"""# {packageName}

Project scaffold created by manageProject.py.

The importable Python package is `{packageName}/`. Install the project with
`pip install -e .` from the Conda environment defined in
`{packageName}Environment.yml`. {runtimeDescription}
Use `from {runtimeModule}.logUtils import getLogger, setApplication` in application code.

## Documentation

- [Architecture](documentation/architecture.md)
- [Deployed Runtime](documentation/runtimeDeployment.md)
- [Roadmap](project/roadmap.md)
- [Current Increment](project/currentIncrement.md)
- [Requirements](project/requirements/requirementsIndex.md)
- [Architecture Decisions](project/adr/adrIndex.md)
- [Release Guide](documentation/howToRelease.md)
- [Repository Layout](documentation/repositoryLayout.md)
- [Requirements Management](documentation/requirementsManagement.md)
- [Testing Process](documentation/testingProcess.md)
- [Agent Workflow](documentation/agentImplementationWorkflow.md)
- [Shared TUI Styling](documentation/tuiStyling.md)
- [Linter Guide](documentation/linter.md)
- [Master Agent Instructions](.github/agent-instructions.md)
"""


TEMPLATE_DIR = Path(__file__).resolve().parent
UI_TEMPLATE_DIR = TEMPLATE_DIR / "ui"
QT_TEMPLATE_DIR = TEMPLATE_DIR / "qt"
UI_TEMPLATE_FILES = [
    "styleUtils.py",
    "mainMenu.py",
    "baseFrame.py",
    "frameTemplate.py",
    "statusFrame.py",
]
QT_TEMPLATE_FILES = [
    "styleUtils.py",
    "mainMenu.py",
    "baseFrame.py",
    "frameTemplate.py",
    "statusFrame.py",
]
PROJECT_TEXT_TEMPLATES = [
    (Path(".gitignore"), GITIGNORE_CONTENT),
    (Path("README.md"), None),
    (Path("documentation") / "architecture.md", ARCHITECTURE_CONTENT),
    (Path("project") / "currentIncrement.md", CURRENT_INCREMENT_CONTENT),
    (Path("project") / "project.yaml", PROJECT_YAML_CONTENT),
    (Path("project") / "roadmap.md", ROADMAP_CONTENT),
    (
        Path("project") / "requirements" / "requirementsIndex.md",
        REQUIREMENTS_INDEX_CONTENT,
    ),
    (
        Path("project") / "requirements" / "templates" / "requirement.md",
        REQUIREMENT_TEMPLATE_CONTENT,
    ),
    (Path("project") / "adr" / "adrIndex.md", ADR_INDEX_CONTENT),
    (Path("project") / "adr" / "templates" / "adr.md", ADR_TEMPLATE_CONTENT),
]

PROJECT_CONTEXT_TEMPLATES = [
    (Path("documentation") / "architecture.md", ARCHITECTURE_CONTENT),
    (Path("project") / "currentIncrement.md", CURRENT_INCREMENT_CONTENT),
    (Path("project") / "project.yaml", PROJECT_YAML_CONTENT),
    (Path("project") / "roadmap.md", ROADMAP_CONTENT),
    (
        Path("project") / "requirements" / "requirementsIndex.md",
        REQUIREMENTS_INDEX_CONTENT,
    ),
    (
        Path("project") / "requirements" / "templates" / "requirement.md",
        REQUIREMENT_TEMPLATE_CONTENT,
    ),
    (Path("project") / "adr" / "adrIndex.md", ADR_INDEX_CONTENT),
    (Path("project") / "adr" / "templates" / "adr.md", ADR_TEMPLATE_CONTENT),
]
MANAGED_COPY_TEMPLATES = sourcesForRole()
ADDON_MANAGED_COPY_TEMPLATES = sourcesForRole("wow-addon")
# Projects use the installed OMP linter; recognised unmodified copies from
# earlier releases are removed during update (requirement 010).
OBSOLETE_LINTER_PATHS = (
    Path("tests") / "runLinter.py",
    Path("tests") / "guiNamingLinter.py",
)
MANAGED_RELOCATIONS = [
    (
        Path(".github") / "repositoryLayout.md",
        Path("documentation") / "repositoryLayout.md",
    ),
    (
        Path(".github") / "requirementsManagement.md",
        Path("documentation") / "requirementsManagement.md",
    ),
    (
        Path(".github") / "howToRelease.md",
        Path("documentation") / "howToRelease.md",
    ),
]
MANAGED_BLOCK_TEMPLATES = [
    (
        Path("pytest.ini"),
        PYTEST_INI_CONTENT,
        PYTEST_MANAGED_BLOCK,
        "#",
    ),
    (
        Path(".pre-commit-config.yaml"),
        PRECOMMIT_CONTENT,
        PRECOMMIT_MANAGED_BLOCK,
        "#",
    ),
    (
        Path(".vscode") / "settings.json",
        VSCODE_SETTINGS_CONTENT,
        VSCODE_MANAGED_BLOCK,
        "//",
    ),
    (
        Path("environment.yml"),
        ENVIRONMENT_CONTENT,
        ENVIRONMENT_MANAGED_BLOCK,
        "#",
    ),
    (
        Path("requirements.txt"),
        REQUIREMENTS_CONTENT,
        REQUIREMENTS_MANAGED_BLOCK,
        "#",
    ),
    (
        Path("dev-requirements.txt"),
        DEV_REQUIREMENTS_CONTENT,
        DEV_REQUIREMENTS_MANAGED_BLOCK,
        "#",
    ),
]

# Exactly one ownership policy for every file createProject can deploy.
FILE_OWNERSHIP = {
    **{path.as_posix(): POLICY_MANAGED_OVERWRITE for _source, path in runtimeFiles()},
    "myStyles.css": POLICY_MANAGED_OVERWRITE,
    "documentation/tuiStyling.md": POLICY_MANAGED_OVERWRITE,
    "AGENTS.md": POLICY_MANAGED_OVERWRITE,
    "CLAUDE.md": POLICY_MANAGED_OVERWRITE,
    ".github/agent-instructions.md": POLICY_MANAGED_OVERWRITE,
    ".github/copilot-instructions.md": POLICY_MANAGED_OVERWRITE,
    "documentation/repositoryLayout.md": POLICY_MANAGED_OVERWRITE,
    "documentation/requirementsManagement.md": POLICY_MANAGED_OVERWRITE,
    "documentation/testingProcess.md": POLICY_MANAGED_OVERWRITE,
    "documentation/agentImplementationWorkflow.md": POLICY_MANAGED_OVERWRITE,
    "documentation/howToRelease.md": POLICY_MANAGED_OVERWRITE,
    "documentation/linter.md": POLICY_MANAGED_OVERWRITE,
    "documentation/legacyIdentifiers.md": POLICY_MANAGED_OVERWRITE,
    "documentation/listEditingInteraction.md": POLICY_MANAGED_OVERWRITE,
    ".php-cs-fixer.dist.php": POLICY_MANAGED_OVERWRITE,
    ".jsbeautifyrc": POLICY_MANAGED_OVERWRITE,
    "documentation/runtimeDeployment.md": POLICY_MANAGED_OVERWRITE,
    "pytest.ini": POLICY_MANAGED_BLOCK_MERGE,
    ".pre-commit-config.yaml": POLICY_MANAGED_BLOCK_MERGE,
    ".vscode/settings.json": POLICY_MANAGED_BLOCK_MERGE,
    "environment.yml": POLICY_MANAGED_BLOCK_MERGE,
    "requirements.txt": POLICY_MANAGED_BLOCK_MERGE,
    "dev-requirements.txt": POLICY_MANAGED_BLOCK_MERGE,
    ".gitignore": POLICY_PROJECT_OWNED_MISSING_ONLY,
    ".github/additional-instructions.md": POLICY_PROJECT_OWNED_MISSING_ONLY,
    "README.md": POLICY_PROJECT_OWNED_MISSING_ONLY,
    "main.py": POLICY_PROJECT_OWNED_MISSING_ONLY,
    "pyproject.toml": POLICY_PROJECT_OWNED_MISSING_ONLY,
    "documentation/architecture.md": POLICY_PROJECT_OWNED_MISSING_ONLY,
    "project/currentIncrement.md": POLICY_PROJECT_OWNED_MISSING_ONLY,
    "project/legacyIdentifiers.md": POLICY_PROJECT_OWNED_MISSING_ONLY,
    "project/project.yaml": POLICY_PROJECT_OWNED_MISSING_ONLY,
    "project/roadmap.md": POLICY_PROJECT_OWNED_MISSING_ONLY,
    "project/requirements/requirementsIndex.md": POLICY_PROJECT_OWNED_MISSING_ONLY,
    "project/requirements/templates/requirement.md": POLICY_PROJECT_OWNED_MISSING_ONLY,
    "project/adr/adrIndex.md": POLICY_PROJECT_OWNED_MISSING_ONLY,
    "project/adr/templates/adr.md": POLICY_PROJECT_OWNED_MISSING_ONLY,
    # wow-addon role (see wowAddon.py)
    "documentation/wowAddon.md": POLICY_MANAGED_OVERWRITE,
    ".luacheckrc": POLICY_MANAGED_BLOCK_MERGE,
    "stylua.toml": POLICY_PROJECT_OWNED_MISSING_ONLY,
    ".pkgmeta": POLICY_PROJECT_OWNED_MISSING_ONLY,
    ".envrc": POLICY_PROJECT_OWNED_MISSING_ONLY,
    "CHANGELOG.md": POLICY_PROJECT_OWNED_MISSING_ONLY,
}
FILE_OWNERSHIP.update(
    {
        f"ui/{name}": POLICY_PROJECT_OWNED_MISSING_ONLY
        for name in ["__init__.py", *UI_TEMPLATE_FILES]
    }
)
FILE_OWNERSHIP.update(
    {
        f"qt/{name}": POLICY_PROJECT_OWNED_MISSING_ONLY
        for name in ["__init__.py", *QT_TEMPLATE_FILES]
    }
)


def ownershipPolicy(destRel: Path | str, packageName: str | None = None) -> str:
    """Return the declared ownership policy for a deployed relative path."""
    key = Path(destRel).as_posix()
    if key in FILE_OWNERSHIP:
        return FILE_OWNERSHIP[key]
    if key.endswith("Environment.yml"):
        return POLICY_MANAGED_BLOCK_MERGE
    if packageName:
        prefix = f"{packageName}/"
        if key == f"{packageName}/__init__.py" or key.startswith(prefix):
            return POLICY_PROJECT_OWNED_MISSING_ONLY
    raise RuntimeError(f"No ownership policy declared for {key}")


def _templateModulesIterate(
    packageName: str,
    includeUi: bool = False,
    includeQt: bool = False,
):
    modules = [
        (TEMPLATE_DIR / "globalVars.py", Path(packageName) / "globalVars.py"),
    ]
    if includeUi:
        modules.extend(
            (UI_TEMPLATE_DIR / src_name, Path(packageName) / "ui" / src_name)
            for src_name in UI_TEMPLATE_FILES
        )
    if includeQt:
        modules.extend(
            (QT_TEMPLATE_DIR / src_name, Path(packageName) / "qt" / src_name)
            for src_name in QT_TEMPLATE_FILES
        )
    return modules


def _projectRoleDetect(basePath: Path) -> str:
    """Infer the existing project role from common repository markers."""
    # A root .toc makes the repository a WoW addon, even if it also holds
    # Python tooling (e.g. a test harness) in a subfolder.
    if wowAddon.isWowAddon(basePath):
        return wowAddon.ROLE

    if (basePath / "main.py").exists():
        return "standalone-application"

    # Inspect packaging metadata without importing or executing project-owned
    # configuration. Console entry points make the package a packaged CLI.
    pyproject = basePath / "pyproject.toml"
    pyprojectContent = ""
    if pyproject.exists():
        try:
            content = pyproject.read_text(encoding="utf-8")
        except OSError:
            content = ""
        pyprojectContent = content
        if "[project.scripts]" in content or "[project.gui-scripts]" in content:
            return "packaged-cli"

    setupCfg = basePath / "setup.cfg"
    if setupCfg.exists():
        try:
            content = setupCfg.read_text(encoding="utf-8")
        except OSError:
            content = ""
        if "console_scripts" in content:
            return "packaged-cli"

    setupPy = basePath / "setup.py"
    if setupPy.exists():
        try:
            content = setupPy.read_text(encoding="utf-8")
        except OSError:
            content = ""
        if "console_scripts" in content:
            return "packaged-cli"

    if (basePath / basePath.name / "__main__.py").is_file():
        return "standalone-application"

    # A setup.py file also identifies legacy packages, even with a flat layout.
    if setupPy.exists() or (basePath / "src").exists():
        return "library"

    # A PEP 621 project without an entry point is an importable package even
    # when it uses a flat package layout rather than src/.
    if "[project]" in pyprojectContent:
        return "library"

    return "unknown"


def _projectIsCanonicalOmp(basePath: Path) -> bool:
    """Return whether the target is this source repository.

    A checkout from before the 0.11 rename keeps the package directory
    ``organiseMyProjects`` and that distribution name. Update must not scaffold
    over either shape.
    """
    pyproject = basePath / "pyproject.toml"
    packageManager = basePath / "myProjects" / "manageProject.py"
    formerManager = basePath / "organiseMyProjects" / "manageProject.py"
    syncUtility = basePath / "syncAgentInstructions.py"
    if not pyproject.is_file() or not syncUtility.is_file():
        return False
    if not packageManager.is_file() and not formerManager.is_file():
        return False

    try:
        content = pyproject.read_text(encoding="utf-8")
    except OSError:
        return False

    return bool(
        re.search(
            r'^\s*name\s*=\s*["\'](?:myProjects|organiseMyProjects)["\']\s*$',
            content,
            re.IGNORECASE | re.MULTILINE,
        )
    )


def _loadSyncModule():
    """Load the sync module from the checkout or installed distribution."""
    modulePath = Path(__file__).resolve().parent.parent / "syncAgentInstructions.py"
    if not modulePath.exists():
        raise RuntimeError(f"sync utility not found at {modulePath}")

    moduleSpec = importlib.util.spec_from_file_location(
        "syncAgentInstructions",
        modulePath,
    )
    if moduleSpec is None or moduleSpec.loader is None:
        raise RuntimeError("could not load sync utility module spec")

    module = importlib.util.module_from_spec(moduleSpec)
    moduleSpec.loader.exec_module(module)
    return module


def createProject(
    projectName,
    dryRun: bool = False,
    includeUi: bool = False,
    includeQt: bool = False,
    localRuntime: bool | None = None,
):

    basePath = Path(projectName)
    if basePath.exists():
        logger.info(f"project '{projectName}' already exists")
        return

    packageName = _packageNameFor(projectName)
    if packageName == "ompr":
        raise ValueError("ompr is reserved for managed myProjects runtime helpers")
    logger.doing(f"creating project at {basePath}")
    logger.value("package name", packageName)
    if localRuntime is not None and not isinstance(localRuntime, bool):
        raise ValueError("runtime choice must be true or false")
    localRuntime = bool(localRuntime)

    # Create folders
    logger.action("creating directories")
    if not dryRun:
        folders = [
            packageName,
            "tests",
            ".github",
            "documentation",
            "project",
            "project/requirements",
            "project/requirements/features",
            "project/requirements/prompt",
            "project/requirements/templates",
            "project/adr",
            "project/adr/templates",
            "project/reviews",
        ]
        if includeUi:
            folders.append(f"{packageName}/ui")
        if includeQt:
            folders.append(f"{packageName}/qt")
        for folder in folders:
            (basePath / folder).mkdir(parents=True, exist_ok=True)

        (basePath / packageName / "__init__.py").write_text("")
        if includeUi:
            (basePath / packageName / "ui" / "__init__.py").touch(exist_ok=True)
        if includeQt:
            (basePath / packageName / "qt" / "__init__.py").touch(exist_ok=True)

    # Create core files
    logger.action("writing core files")
    if not dryRun:
        (basePath / ".gitignore").write_text(GITIGNORE_CONTENT)
        (basePath / _environmentFileName(packageName)).write_text(
            _environmentContentBuild(packageName)
        )
        (basePath / "pyproject.toml").write_text(
            _pyprojectContentBuild(
                str(projectName),
                includeUi=includeUi,
                includeQt=includeQt,
                localRuntime=localRuntime,
            )
        )
        (basePath / "README.md").write_text(
            _readmeContentBuild(projectName, localRuntime)
        )
        (basePath / "documentation" / "architecture.md").write_text(
            ARCHITECTURE_CONTENT
        )
        (basePath / "project" / "currentIncrement.md").write_text(
            CURRENT_INCREMENT_CONTENT
        )
        (basePath / "project" / "project.yaml").write_text(PROJECT_YAML_CONTENT)
        (basePath / "project" / "roadmap.md").write_text(ROADMAP_CONTENT)
        (basePath / "project" / "requirements" / "requirementsIndex.md").write_text(
            REQUIREMENTS_INDEX_CONTENT
        )
        (
            basePath / "project" / "requirements" / "templates" / "requirement.md"
        ).write_text(REQUIREMENT_TEMPLATE_CONTENT)
        (basePath / "project" / "adr" / "adrIndex.md").write_text(ADR_INDEX_CONTENT)
        (basePath / "project" / "adr" / "templates" / "adr.md").write_text(
            ADR_TEMPLATE_CONTENT
        )

    # Use the same guidance inventory as update and remote sync.
    for source, target in MANAGED_COPY_TEMPLATES:
        _managedCopyUpdate(source, basePath / target, dryRun)

    runtimeReconcile(basePath, localRuntime, dryRun=dryRun, logger=logger)

    # Copy template modules into the new project
    logger.action("copying template modules")
    if not dryRun:
        for src, destRel in _templateModulesIterate(packageName, includeUi, includeQt):
            dest = basePath / destRel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(src, dest)

    if includeUi or includeQt:
        logger.action("writing package entry point")
        if not dryRun:
            content = PACKAGE_MAIN_CONTENT
            if localRuntime:
                content = content.replace(
                    "from myProjects.logUtils", "from ompr.logUtils"
                )
            (basePath / packageName / "__main__.py").write_text(content)

    # Create .pre-commit-config.yaml
    logger.action("writing .pre-commit-config.yaml")
    if not dryRun:
        (basePath / ".pre-commit-config.yaml").write_text(PRECOMMIT_CONTENT)

    # Create pytest config
    logger.action("writing pytest.ini")
    if not dryRun:
        (basePath / "pytest.ini").write_text(PYTEST_INI_CONTENT)

    # Create VSCode settings
    logger.action("writing .vscode/settings.json")
    if not dryRun:
        (basePath / ".vscode").mkdir(exist_ok=True)
        (basePath / ".vscode" / "settings.json").write_text(VSCODE_SETTINGS_CONTENT)

    _sharedStylesDeploy(basePath, dryRun)
    _onboardingScaffoldEnsure(basePath, dryRun)

    # Initialize git and install pre-commit
    logger.action("initializing git repository")
    if not dryRun:
        try:
            subprocess.run(["git", "init"], cwd=basePath, check=True)
            subprocess.run(["pre-commit", "install"], cwd=basePath, check=True)
            logger.done("git initialized and pre-commit hook installed")
        except Exception as e:
            logger.error(f"Could not initialize git or install pre-commit: {e}")

    _requirementLayoutMaintain(basePath, dryRun)
    from myProjects.languageFormat import languageFormatEnsure

    languageFormatEnsure(basePath, dryRun)
    logger.done(f"project '{projectName}' created")
    if dryRun:
        logger.info("create simulation complete: no changes were applied")


def _fileActionLog(dest: Path, existsAlready: bool, dryRun: bool) -> None:
    """Log a create/update. Dry-run wording is independent of logger prefixing."""
    if dryRun:
        verb = "would update" if existsAlready else "would create"
    else:
        verb = "updated" if existsAlready else "created"
    logger.action(f"{verb} {dest}")


def _executableBitCopy(src: Path, dest: Path, dryRun: bool) -> None:
    """Preserve or restore executable permission on deployed shell helpers."""
    if dryRun or not dest.exists():
        return
    sourceIsExecutable = src.exists() and bool(src.stat().st_mode & statModule.S_IXUSR)
    if sourceIsExecutable or dest.suffix == ".sh":
        dest.chmod(
            dest.stat().st_mode
            | statModule.S_IXUSR
            | statModule.S_IXGRP
            | statModule.S_IXOTH
        )


def _fileCopyIfNewer(src: Path, dest: Path, dryRun: bool = False):
    if not dryRun:
        dest.parent.mkdir(parents=True, exist_ok=True)
    if not dest.exists() or src.stat().st_mtime > dest.stat().st_mtime:
        _fileActionLog(dest, dest.exists(), dryRun)
        if not dryRun:
            shutil.copy(src, dest)
            _executableBitCopy(src, dest, dryRun)


def _textFileUpdate(dest: Path, content: str, dryRun: bool = False):
    if not dryRun:
        dest.parent.mkdir(parents=True, exist_ok=True)
    new_bytes = content.encode("utf-8")
    existsAlready = dest.exists()
    try:
        current = dest.read_bytes() if existsAlready else None
    except OSError:
        current = None

    if current != new_bytes:
        _fileActionLog(dest, existsAlready, dryRun)
        if not dryRun:
            dest.write_bytes(new_bytes)


def _managedContentBuild(sourceContent: str, suffix: str = ".md") -> str:
    """Add the scaffold release marker to canonical managed content."""
    return managedContentBuild(sourceContent, suffix=suffix)


def _managedContentBody(content: str) -> tuple[str, int]:
    """Return content without leading OMP release markers and their count."""
    return managedContentBody(content)


def _managedCopyUpdate(src: Path, dest: Path, dryRun: bool = False):
    """Deploy a managed file only when its substantive content changed."""
    # The canonical repository is the source of managed files. Never wrap or
    # rewrite a source file when updateProject targets the source checkout.
    if src.resolve() == dest.resolve():
        return

    managedContent = _managedContentBuild(
        src.read_text(encoding="utf-8"), suffix=dest.suffix
    )

    # A release-marker-only change would create noise without changing the
    # managed guidance or code. Preserve the marker from the release that last
    # changed the file's substantive content.
    if dest.exists():
        try:
            currentContent = dest.read_text(encoding="utf-8")
        except OSError:
            currentContent = ""
        currentBody, currentMarkerCount = _managedContentBody(currentContent)
        managedBody, _ = _managedContentBody(managedContent)
        if currentMarkerCount == 1 and currentBody == managedBody:
            _executableBitCopy(src, dest, dryRun)
            return

    _textFileUpdate(
        dest,
        managedContent,
        dryRun,
    )
    _executableBitCopy(src, dest, dryRun)


def _createTextFileIfMissing(dest: Path, content: str, dryRun: bool = False):
    if dest.exists():
        return
    if not dryRun:
        dest.parent.mkdir(parents=True, exist_ok=True)
    _fileActionLog(dest, False, dryRun)
    if not dryRun:
        dest.write_text(content)


def _fileCopyIfMissing(src: Path, dest: Path, dryRun: bool = False):
    if dest.exists():
        return
    if not dryRun:
        dest.parent.mkdir(parents=True, exist_ok=True)
    _fileActionLog(dest, False, dryRun)
    if not dryRun:
        shutil.copy(src, dest)
        _executableBitCopy(src, dest, dryRun)


def _managedBlockMerge(
    dest: Path,
    fullContent: str,
    blockInner: str,
    commentPrefix: str,
    dryRun: bool = False,
) -> None:
    """Create a missing project-owned file or merge its OMP-managed block."""
    if not dest.exists():
        _textFileUpdate(dest, fullContent, dryRun)
        return

    try:
        existing = dest.read_text(encoding="utf-8")
    except OSError:
        existing = ""
    merged = managedBlockMergeText(
        existing,
        blockInner,
        commentPrefix,
        jsonStyle=dest.suffix == ".json",
    )
    if merged != existing:
        _fileActionLog(dest, True, dryRun)
        if not dryRun:
            dest.write_text(merged, encoding="utf-8")


def _projectContextEnsure(basePath: Path, dryRun: bool) -> None:
    """Seed the same missing context for migrate and update, without clobbering it."""
    role = _projectRoleDetect(basePath)
    toc = wowAddon.addonTocFind(basePath)
    for destRel, content in PROJECT_CONTEXT_TEMPLATES:
        # Do not block an existing deterministic legacy-index migration.
        if legacyIndexFind(basePath, destRel) is not None:
            continue
        if destRel == Path("project/project.yaml"):
            if toc is not None:
                fields = wowAddon.tocFieldsRead(toc)
                content = wowAddon.projectYamlContentBuild(
                    toc.stem,
                    wowAddon.flavourDetect(fields.get("Interface", "")),
                    version=fields.get("Version", "0.1.0"),
                    description=fields.get("Notes", "World of Warcraft addon"),
                )
            else:
                content = PROJECT_YAML_CONTENT.replace(
                    'name: "project"', "name: " + json.dumps(basePath.name)
                ).replace('role: "library"', "role: " + json.dumps(role))
                if role == "unknown":
                    content = content.replace('runtime: "python3.12"\n', "")
            path = basePath / destRel
            if path.is_file():
                existing = path.read_text(encoding="utf-8")
                # runtimeReconcile may already have created only localRuntime.
                # Fill the role once; explicit consumer roles remain authoritative.
                if re.search(r"(?m)^role\s*:", existing) is None:
                    roleLine = "role: " + json.dumps(role) + "\n"
                    _textFileUpdate(
                        path,
                        existing
                        + ("" if not existing or existing.endswith("\n") else "\n")
                        + roleLine,
                        dryRun,
                    )
                continue
        ownershipPolicy(destRel)
        _createTextFileIfMissing(basePath / destRel, content, dryRun)


def migrateProject(projectName, dryRun: bool = False):
    """Add missing OMP project-management/context structures without creating application scaffolding or overwriting project-owned files."""
    basePath = Path(projectName)
    if not basePath.exists():
        logger.info(f"project '{projectName}' does not exist")
        return

    logger.doing(f"migrating project context at {basePath}")
    contextFolders = [
        "documentation",
        "project",
        "project/requirements",
        "project/requirements/features",
        "project/requirements/prompt",
        "project/requirements/templates",
        "project/adr",
        "project/adr/templates",
        "project/reviews",
    ]

    logger.action("ensuring project context directories")
    if not dryRun:
        for folder in contextFolders:
            (basePath / folder).mkdir(parents=True, exist_ok=True)

    _projectContextEnsure(basePath, dryRun)
    _onboardingScaffoldEnsure(basePath, dryRun)

    _requirementLayoutMaintain(basePath, dryRun)
    from myProjects.languageFormat import languageFormatEnsure

    languageFormatEnsure(basePath, dryRun)
    logger.done("project context migrated")
    if dryRun:
        logger.info("migration simulation complete: no changes were applied")


def _requirementLayoutMaintain(basePath: Path, dryRun: bool = False) -> None:
    """Apply requirement 004 layout migration, 016 naming correction, then index."""
    layoutMigrate(basePath, dryRun=dryRun, logger=logger)
    # Names are corrected after layout migration has produced flat files, and
    # before the prompt index is refreshed against the corrected prompt names.
    requirementNamesCorrect(basePath, dryRun=dryRun, logger=logger)
    promptIndexEnsure(basePath, dryRun=dryRun, logger=logger)


# A mistaken wrapper classification deletes the file. Anything this grammar does
# not recognise stays project-owned: check still reports it, and update leaves it.
_LINTER_PACKAGES = ("myProjects", "organiseMyProjects")
_LINTER_CALLABLES = {
    f"{package}.{module}": names
    for package in _LINTER_PACKAGES
    for module, names in (
        ("runLinter", {"main"}),
        ("guiNamingLinter", {"lintFile", "lintGuiNaming"}),
    )
}
_WRAPPER_HELPERS = {"runpy", "subprocess", "sys"}
_SUBPROCESS_LAUNCH = {"run", "call", "check_call"}
_EXECUTABLE_NODES = (
    ast.Call,
    ast.Lambda,
    ast.IfExp,
    ast.Await,
    ast.Yield,
    ast.YieldFrom,
    ast.NamedExpr,
    ast.ListComp,
    ast.SetComp,
    ast.DictComp,
    ast.GeneratorExp,
)


class _ObsoleteLinterBindings:
    """Names a legacy linter script may bind while remaining a pure forwarder."""

    def __init__(self) -> None:
        self.modules: dict[str, str] = {}
        self.chains: dict[str, set[str]] = {}
        self.callables: dict[str, tuple[str, str]] = {}
        self.values: dict[str, str] = {}
        self.functions: dict[str, bool] = {}


def _obsoleteLinterRecognised(path: Path) -> bool:
    """Recognise only unmodified current or explicitly managed linter copies."""
    try:
        deployed = path.read_text(encoding="utf-8")
        canonical = (TEMPLATE_DIR / path.name).read_text(encoding="utf-8")
    except OSError:
        return False

    deployedBody, markerCount = _managedContentBody(deployed)
    canonicalBody, _ = _managedContentBody(canonical)
    if markerCount:
        return deployedBody == canonicalBody
    return deployed == canonical


def _wrapperModuleBind(
    state: _ObsoleteLinterBindings, full: str, alias: str | None
) -> None:
    """Record an imported module, either under an alias or its package root."""
    if alias:
        state.modules[alias] = full
        return
    root = full.split(".", 1)[0]
    state.chains.setdefault(root, set()).add(full)
    state.modules.setdefault(root, root)


def _wrapperFromImport(
    state: _ObsoleteLinterBindings, module: str, name: str, local: str
) -> bool:
    """Record one from-import when it only binds a linter or a launch helper."""
    allowed = _LINTER_CALLABLES.get(module)
    if allowed is not None:
        if name not in allowed:
            return False
        state.callables[local] = (module, name)
        return True
    if module in _LINTER_PACKAGES and name in {"runLinter", "guiNamingLinter"}:
        state.modules[local] = f"{module}.{name}"
        return True
    if module == "runpy" and name == "run_module":
        state.callables[local] = ("runpy", "run_module")
        return True
    if module == "subprocess" and name in _SUBPROCESS_LAUNCH:
        state.callables[local] = ("subprocess", name)
        return True
    if module == "sys" and name == "exit":
        state.callables[local] = ("sys", "exit")
        return True
    if module == "sys" and name in {"executable", "argv"}:
        state.values[local] = f"sys.{name}"
        return True
    return False


def _wrapperImport(node: ast.stmt, state: _ObsoleteLinterBindings) -> bool:
    """Accept only imports that bind the installed linter or its launch helpers."""
    if isinstance(node, ast.Import):
        for alias in node.names:
            if (
                alias.name not in _LINTER_CALLABLES
                and alias.name not in _WRAPPER_HELPERS
            ):
                return False
            _wrapperModuleBind(state, alias.name, alias.asname)
        return True
    if isinstance(node, ast.ImportFrom):
        if node.level or node.module is None:
            return False
        for alias in node.names:
            if alias.name == "*":
                return False
            local = alias.asname or alias.name
            if not _wrapperFromImport(state, node.module, alias.name, local):
                return False
        return True
    return False


def _wrapperTreePassive(node: ast.AST) -> bool:
    """Return whether a value carries no call or other executable syntax."""
    return not any(isinstance(item, _EXECUTABLE_NODES) for item in ast.walk(node))


def _wrapperSysValue(node: ast.AST, state: _ObsoleteLinterBindings) -> str | None:
    """Return executable or argv when the node is that sys value."""
    if isinstance(node, ast.Name):
        bound = state.values.get(node.id, "")
        if bound in {"sys.executable", "sys.argv"}:
            return bound.rsplit(".", 1)[1]
        return None
    if not isinstance(node, ast.Attribute) or not isinstance(node.value, ast.Name):
        return None
    boundModule = state.modules.get(node.value.id)
    if boundModule != "sys" and "sys" not in state.chains.get(node.value.id, set()):
        return None
    if node.attr in {"executable", "argv"}:
        return node.attr
    return None


def _wrapperArgvElement(node: ast.AST, state: _ObsoleteLinterBindings) -> str | None:
    """Return a constant argv token, or skip for sys.executable and sys.argv."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    target = node.value if isinstance(node, ast.Starred) else node
    if isinstance(target, ast.Subscript):
        target = target.value
    if _wrapperSysValue(target, state) in {"executable", "argv"}:
        return ""
    return None


def _wrapperArgvSelectsLinter(call: ast.Call, state: _ObsoleteLinterBindings) -> bool:
    """Return whether python -m is aimed at an installed linter module."""
    if not call.args or not isinstance(call.args[0], (ast.List, ast.Tuple)):
        return False
    if any(
        keyword.arg is None or not _wrapperTreePassive(keyword.value)
        for keyword in call.keywords
    ):
        return False
    tokens: list[str] = []
    for element in call.args[0].elts:
        token = _wrapperArgvElement(element, state)
        if token is None:
            return False
        tokens.append(token)
    return any(
        token == "-m" and nxt in _LINTER_CALLABLES
        for token, nxt in zip(tokens, tokens[1:])
    )


def _wrapperRunModuleSelectsLinter(call: ast.Call) -> bool:
    """Return whether run_module targets an installed linter and nothing else."""
    moduleName = call.args[0] if call.args else None
    for keyword in call.keywords:
        if keyword.arg is None:
            return False
        if keyword.arg == "mod_name":
            moduleName = keyword.value
        elif not _wrapperTreePassive(keyword.value):
            return False
    for extra in call.args[1:]:
        if not _wrapperTreePassive(extra):
            return False
    return (
        isinstance(moduleName, ast.Constant) and moduleName.value in _LINTER_CALLABLES
    )


def _wrapperCallIdentity(
    func: ast.expr, state: _ObsoleteLinterBindings
) -> tuple[str, str] | None:
    """Classify a call target as linter, subprocess, runpy, exit, or local function."""
    if isinstance(func, ast.Name):
        if func.id in state.functions:
            return ("function", func.id)
        if func.id == "SystemExit":
            return ("exit", "")
        bound = state.callables.get(func.id)
        if bound is None:
            return None
        module, attr = bound
        if attr in _LINTER_CALLABLES.get(module, set()):
            return ("linter", module)
        if module == "subprocess" and attr in _SUBPROCESS_LAUNCH:
            return ("subprocess", attr)
        if module == "runpy" and attr == "run_module":
            return ("runpy", attr)
        if module == "sys" and attr == "exit":
            return ("exit", "")
        return None

    names: list[str] = []
    cursor: ast.expr = func
    while isinstance(cursor, ast.Attribute):
        names.append(cursor.attr)
        cursor = cursor.value
    if not isinstance(cursor, ast.Name) or not names:
        return None
    names.reverse()
    root = cursor.id
    attr = names[-1]
    if len(names) == 1:
        bound = state.modules.get(root, "")
        modulePath = bound
    else:
        modulePath = ".".join([root, *names[:-1]])
        if modulePath not in state.chains.get(root, set()):
            return None
    if attr in _LINTER_CALLABLES.get(modulePath, set()):
        return ("linter", modulePath)
    if modulePath == "subprocess" and attr in _SUBPROCESS_LAUNCH:
        return ("subprocess", attr)
    if modulePath == "runpy" and attr == "run_module":
        return ("runpy", attr)
    if modulePath == "sys" and attr == "exit":
        return ("exit", "")
    return None


def _wrapperExpression(expr: ast.expr, state: _ObsoleteLinterBindings) -> bool | None:
    """Return True when expr launches the linter, False when it only exits, or None."""
    if isinstance(expr, ast.Attribute) and expr.attr == "returncode":
        return _wrapperExpression(expr.value, state)
    if not isinstance(expr, ast.Call):
        return None
    identity = _wrapperCallIdentity(expr.func, state)
    if identity is None:
        return None
    kind, detail = identity
    if kind == "linter":
        nodes = [*expr.args, *(keyword.value for keyword in expr.keywords)]
        if any(not _wrapperTreePassive(node) for node in nodes):
            return None
        return True
    if kind == "subprocess":
        return True if _wrapperArgvSelectsLinter(expr, state) else None
    if kind == "runpy":
        return True if _wrapperRunModuleSelectsLinter(expr) else None
    if kind == "exit":
        if expr.keywords or len(expr.args) > 1:
            return None
        if not expr.args:
            return False
        if isinstance(expr.args[0], ast.Constant):
            return False
        return _wrapperExpression(expr.args[0], state)
    if kind == "function":
        nodes = [*expr.args, *(keyword.value for keyword in expr.keywords)]
        if any(not _wrapperTreePassive(node) for node in nodes):
            return None
        return state.functions[detail]
    return None


def _wrapperArgumentsPassive(args: ast.arguments) -> bool:
    """Reject function defaults and annotations that execute code."""
    nodes: list[ast.AST | None] = [
        *args.defaults,
        *args.kw_defaults,
        *(arg.annotation for arg in [*args.posonlyargs, *args.args, *args.kwonlyargs]),
    ]
    for vararg in (args.vararg, args.kwarg):
        if vararg is not None:
            nodes.append(vararg.annotation)
    return all(node is None or _wrapperTreePassive(node) for node in nodes)


def _wrapperFunction(node: ast.FunctionDef, state: _ObsoleteLinterBindings) -> bool:
    """Accept a function whose body only forwards, and remember whether it launches."""
    if node.decorator_list or not _wrapperArgumentsPassive(node.args):
        return False
    # The definition shadows an imported callable of the same name.
    state.callables.pop(node.name, None)
    state.modules.pop(node.name, None)
    state.values.pop(node.name, None)
    state.chains.pop(node.name, None)
    accepted, launches = _wrapperBody(node.body, state, nested=True, docstring=True)
    if not accepted:
        return False
    state.functions[node.name] = launches
    return True


def _wrapperMainGuard(statement: ast.If) -> bool:
    """Return whether this is if __name__ == "__main__" in either order."""
    test = statement.test
    if (
        not isinstance(test, ast.Compare)
        or len(test.ops) != 1
        or len(test.comparators) != 1
    ):
        return False
    if not isinstance(test.ops[0], ast.Eq):
        return False
    sides = (test.left, test.comparators[0])
    name = any(isinstance(side, ast.Name) and side.id == "__name__" for side in sides)
    literal = any(
        isinstance(side, ast.Constant) and side.value == "__main__" for side in sides
    )
    return name and literal


def _wrapperStatement(
    statement: ast.stmt,
    state: _ObsoleteLinterBindings,
    *,
    nested: bool,
    docstring: bool,
) -> bool | None:
    """Return True when the statement launches the linter, False when allowed, or None."""
    if isinstance(statement, ast.Pass):
        return False
    if isinstance(statement, (ast.Import, ast.ImportFrom)):
        return False if _wrapperImport(statement, state) else None
    if isinstance(statement, ast.FunctionDef):
        if nested or not _wrapperFunction(statement, state):
            return None
        return False
    if isinstance(statement, ast.Expr):
        value = statement.value
        if (
            docstring
            and isinstance(value, ast.Constant)
            and isinstance(value.value, str)
        ):
            return False
        return _wrapperExpression(value, state)
    if isinstance(statement, ast.If):
        if not _wrapperMainGuard(statement):
            return None
        accepted, launches = _wrapperBody(
            statement.body, state, nested=nested, docstring=False
        )
        if not accepted:
            return None
        if not statement.orelse:
            return launches
        otherAccepted, otherLaunches = _wrapperBody(
            statement.orelse, state, nested=nested, docstring=False
        )
        if not otherAccepted:
            return None
        return launches or otherLaunches
    if isinstance(statement, ast.Raise):
        if statement.cause is not None or statement.exc is None:
            return None
        exc = statement.exc
        if isinstance(exc, ast.Name) and exc.id == "SystemExit":
            return False
        if isinstance(exc, ast.Call):
            return _wrapperExpression(exc, state)
        return None
    return None


def _wrapperBody(
    body: list[ast.stmt],
    state: _ObsoleteLinterBindings,
    *,
    nested: bool,
    docstring: bool,
) -> tuple[bool, bool]:
    """Return whether every statement is a forward, and whether one launches."""
    launches = False
    for index, statement in enumerate(body):
        outcome = _wrapperStatement(
            statement,
            state,
            nested=nested,
            docstring=docstring and index == 0,
        )
        if outcome is None:
            return False, False
        launches = launches or outcome
    return True, launches


def _obsoleteLinterWrapper(path: Path) -> bool:
    """Return whether the file only forwards to an installed OMP linter."""
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except (OSError, SyntaxError, UnicodeError):
        return False
    accepted, launches = _wrapperBody(
        tree.body, _ObsoleteLinterBindings(), nested=False, docstring=True
    )
    return accepted and launches


def obsoleteLinterKind(path: Path) -> str:
    """Classify a legacy linter file as copy, wrapper, or project.

    copy is byte-identical to the installed linter, or the same managed body.
    wrapper only imports and calls the installed linter. project is everything
    else, including an empty or custom script, which update must not rewrite.
    """
    if _obsoleteLinterRecognised(path):
        return "copy"
    if _obsoleteLinterWrapper(path):
        return "wrapper"
    return "project"


def _obsoleteLintersRemove(basePath: Path, dryRun: bool = False) -> None:
    """Remove recognised old linter copies and wrappers; keep project-owned files."""
    for relative in OBSOLETE_LINTER_PATHS:
        path = basePath / relative
        if not path.is_file():
            continue
        kind = obsoleteLinterKind(path)
        if kind == "project":
            logger.info(
                "obsolete linter preserved because it is project-owned and was not rewritten: "
                f"{path}"
            )
            continue
        label = (
            "obsolete managed linter" if kind == "copy" else "obsolete linter wrapper"
        )
        if dryRun:
            logger.action(f"would remove {label} {path}")
            continue
        path.unlink()
        logger.action(f"removed {label} {path}")


def _sharedStylesDeploy(basePath: Path, dryRun: bool = False) -> None:
    """Deploy the shared theme while preserving deliberately project-owned CSS."""
    if basePath.name.casefold() == "clanneolas":
        return
    destination = basePath / "myStyles.css"
    source = TEMPLATE_DIR / "myStyles.css"
    # Existing unmarked themes are application-owned. Adoption is explicit;
    # subsequent managed copies are refreshed through the normal update path.
    if destination.exists() and not _fileIsOmpManaged(destination):
        if destination.read_text(encoding="utf-8") != source.read_text(
            encoding="utf-8"
        ):
            logger.info(f"project-owned stylesheet preserved: {destination}")
            return
    ownershipPolicy("myStyles.css")
    _managedCopyUpdate(source, destination, dryRun)


def _fileIsOmpManaged(path: Path) -> bool:
    """Return whether a file carries an OMP deployment or sync marker."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return False
    _body, markerCount = managedContentBody(text)
    return markerCount > 0


def _managedPathRelocate(basePath: Path, dryRun: bool = False) -> None:
    """Move recognised OMP-managed files to their canonical 0.6 paths."""
    for oldRel, newRel in MANAGED_RELOCATIONS:
        oldPath = basePath / oldRel
        if not oldPath.exists() or not oldPath.is_file():
            continue
        if not _fileIsOmpManaged(oldPath):
            logger.info(
                f"legacy path preserved because ownership is ambiguous: {oldPath}"
            )
            continue
        if dryRun:
            logger.action(f"would remove obsolete managed file {oldPath}")
        else:
            logger.action(f"removed obsolete managed file {oldPath}")
            oldPath.unlink()


def _migrateManagedNames(basePath: Path, dryRun: bool = False) -> None:
    """Safely migrate only unambiguous legacy OMP-managed filenames."""
    testsPath = basePath / "tests"
    if testsPath.is_dir():
        for source in sorted(testsPath.glob("test_[A-Z]*.py")):
            concept = source.name.removeprefix("test_")
            destination = source.with_name(f"test_{concept[0].lower()}{concept[1:]}")
            if destination.exists():
                logger.info(f"test rename skipped because target exists: {destination}")
                continue
            logger.action(f"renamed {source} to {destination}")
            if not dryRun:
                source.rename(destination)

    featuresPath = basePath / "project" / "requirements" / "features"
    promptsPath = basePath / "project" / "requirements" / "prompt"
    if featuresPath.is_dir() and promptsPath.is_dir():
        for source in sorted(promptsPath.glob("*.prompt.md")):
            destination = source.with_name(source.name.replace(".prompt.md", ".md"))
            matchingFeature = featuresPath / destination.name
            if not matchingFeature.exists() or destination.exists():
                logger.info(
                    f"prompt rename skipped because mapping is ambiguous: {source}"
                )
                continue
            logger.action(f"renamed {source} to {destination}")
            if not dryRun:
                source.rename(destination)
                requirementsIndex = basePath / "project" / "requirements" / "README.md"
                if requirementsIndex.exists():
                    indexText = requirementsIndex.read_text(encoding="utf-8")
                    updatedText = indexText.replace(source.name, destination.name)
                    if updatedText != indexText:
                        requirementsIndex.write_text(updatedText, encoding="utf-8")


def updateProject(
    projectName,
    dryRun: bool = False,
    includeUi: bool = False,
    includeQt: bool = False,
    localRuntime: bool | None = None,
):
    """Refresh managed project files while preserving project-owned scaffolds."""

    basePath = Path(projectName)
    if not basePath.exists():
        logger.info(f"project '{projectName}' does not exist")
        return

    logger.doing(f"updating project at {basePath}")
    detectedRole = _projectRoleDetect(basePath)
    logger.value("detected role", detectedRole)
    if includeUi or includeQt:
        logger.info(
            "update does not install or infer ui scaffolds; --ui/--qt apply to create only"
        )
    if _projectIsCanonicalOmp(basePath):
        logger.info(
            "canonical omp repository detected: scaffold deployment is not applicable"
        )
        logger.done("project unchanged")
        return

    if detectedRole == wowAddon.ROLE:
        if localRuntime:
            raise ValueError("wow addons do not support --runtime")
        _wowAddonUpdate(basePath, dryRun)
        logger.done("project updated")
        if dryRun:
            logger.info("update simulation complete: no changes were applied")
        return

    # Reconcile before unrelated scaffold mutations: blockers preserve the project.
    enabled = runtimeReconcile(basePath, localRuntime, dryRun=dryRun, logger=logger)
    _obsoleteLintersRemove(basePath, dryRun)

    applicationRoles = {"standalone-application"}
    if detectedRole not in applicationRoles:
        logger.info(
            "preserving packaged/library layout: main.py, src/globalvars.py and ui "
            "templates are not added"
        )

    logger.action("ensuring managed directories")
    if not dryRun:
        (basePath / ".github").mkdir(parents=True, exist_ok=True)

    # Keep the existing pytest authority and the selected Conda environment;
    # update must not introduce a second configuration beside project policy.
    try:
        projectConfig = configRead(basePath)
    except (OSError, ValueError):
        projectConfig = {}
    for destRel, content, blockInner, commentPrefix in MANAGED_BLOCK_TEMPLATES:
        if destRel == Path("pytest.ini") and (
            not (basePath / destRel).exists()
            and "ini_options" in projectConfig.get("tool", {}).get("pytest", {})
        ):
            continue
        if destRel == Path("environment.yml"):
            destRel = environmentPath(basePath).relative_to(basePath)
            content = _environmentContentBuild(basePath.name)
        if destRel == Path(".pre-commit-config.yaml"):
            from myProjects.languageFormat import (
                preCommitBlockBuild,
                preCommitContentBuild,
            )

            blockInner = preCommitBlockBuild(basePath)
            content = preCommitContentBuild(basePath)
        ownershipPolicy(destRel)
        _managedBlockMerge(
            basePath / destRel, content, blockInner, commentPrefix, dryRun
        )

    for src, destRel in MANAGED_COPY_TEMPLATES:
        ownershipPolicy(destRel)
        _managedCopyUpdate(src, basePath / destRel, dryRun)

    # OMP 0.5 migrations are deliberately limited to deterministic legacy
    # names. Existing destinations are never overwritten.
    _migrateManagedNames(basePath, dryRun)
    _managedPathRelocate(basePath, dryRun)

    from myProjects.languageFormat import languageFormatEnsure

    languageFormatEnsure(basePath, dryRun)
    blackTargetEnsure(basePath, dryRun, logger)
    _sharedStylesDeploy(basePath, dryRun)
    _projectContextEnsure(basePath, dryRun)
    _onboardingScaffoldEnsure(basePath, dryRun)
    _requirementLayoutMaintain(basePath, dryRun)
    if enabled:
        runtimeMigrationReport(basePath, logger)

    logger.done("project updated")
    if dryRun:
        logger.info("update simulation complete: no changes were applied")


def _wowAddonManagedFiles(addonName: str):
    """Yield (relative path, full content, managed block, comment prefix)."""
    yield (
        Path(".pre-commit-config.yaml"),
        wowAddon.PRECOMMIT_CONTENT,
        wowAddon.PRECOMMIT_MANAGED_BLOCK,
        "#",
    )
    yield (
        Path(".luacheckrc"),
        wowAddon.luacheckrcContentBuild(addonName),
        wowAddon.LUACHECK_MANAGED_BLOCK,
        "--",
    )
    yield (
        Path(wowAddon.environmentFileName(addonName)),
        wowAddon.ENVIRONMENT_CONTENT,
        wowAddon.ENVIRONMENT_MANAGED_BLOCK,
        "#",
    )
    yield (
        Path(".vscode") / "settings.json",
        wowAddon.VSCODE_SETTINGS_CONTENT,
        wowAddon.VSCODE_MANAGED_BLOCK,
        "//",
    )


def _wowAddonProjectFiles(addonName: str, flavour: str):
    """Yield (relative path, content) for project-owned addon files."""
    yield Path(".gitignore"), wowAddon.GITIGNORE_CONTENT
    yield Path(".envrc"), wowAddon.ENVRC_CONTENT
    yield Path("stylua.toml"), wowAddon.STYLUA_CONTENT
    yield Path(".pkgmeta"), wowAddon.pkgmetaContentBuild(addonName)
    yield Path("CHANGELOG.md"), wowAddon.CHANGELOG_CONTENT
    yield Path("README.md"), wowAddon.readmeContentBuild(addonName, flavour)


def _wowAddonUpdate(basePath: Path, dryRun: bool = False) -> None:
    """Refresh a WoW addon's managed files; never add Python scaffolding."""
    toc = wowAddon.addonTocFind(basePath)
    addonName = toc.stem if toc is not None else wowAddon.addonNameFor(basePath)
    logger.value("addon", addonName)
    logger.info("wow addon: python package, pyproject and ompr runtime are not added")

    for destRel, content, blockInner, commentPrefix in _wowAddonManagedFiles(addonName):
        ownershipPolicy(destRel)
        _managedBlockMerge(
            basePath / destRel, content, blockInner, commentPrefix, dryRun
        )

    for src, destRel in ADDON_MANAGED_COPY_TEMPLATES:
        ownershipPolicy(destRel)
        _managedCopyUpdate(src, basePath / destRel, dryRun)

    # Project-owned addon files are seeded when missing, never overwritten.
    fields = wowAddon.tocFieldsRead(toc) if toc is not None else {}
    flavour = wowAddon.flavourDetect(fields.get("Interface", ""))
    for destRel, content in _wowAddonProjectFiles(addonName, flavour):
        ownershipPolicy(destRel)
        _createTextFileIfMissing(basePath / destRel, content, dryRun)

    _migrateManagedNames(basePath, dryRun)
    _managedPathRelocate(basePath, dryRun)
    _projectContextEnsure(basePath, dryRun)
    _onboardingScaffoldEnsure(basePath, dryRun)
    _requirementLayoutMaintain(basePath, dryRun)

    if toc is not None:
        missing = [key for key in wowAddon.REQUIRED_TOC_FIELDS if key not in fields]
        if missing:
            logger.warning(f"{toc.name} is missing: {', '.join(missing)}")


def createWowAddon(
    projectName,
    flavour: str = wowAddon.DEFAULT_FLAVOUR,
    dryRun: bool = False,
):
    """Create a WoW addon repository: .toc and Lua at the root, no Python package."""
    basePath = Path(projectName)
    if basePath.exists():
        logger.info(f"project '{projectName}' already exists")
        return
    if flavour not in wowAddon.FLAVOURS:
        raise ValueError(
            f"unknown flavour '{flavour}': use one of {', '.join(wowAddon.FLAVOURS)}"
        )

    addonName = wowAddon.addonNameFor(projectName)
    logger.doing(f"creating wow addon at {basePath}")
    logger.value("addon name", addonName)
    logger.value("flavour", flavour)

    logger.action("creating directories")
    if not dryRun:
        for folder in [
            ".github",
            "documentation",
            "project/requirements/features",
            "project/requirements/prompt",
            "project/requirements/templates",
            "project/adr/templates",
            "project/reviews",
        ]:
            (basePath / folder).mkdir(parents=True, exist_ok=True)

    logger.action("writing addon files")
    if not dryRun:
        (basePath / f"{addonName}.toc").write_text(
            wowAddon.tocContentBuild(addonName, flavour)
        )
        (basePath / f"{addonName}.lua").write_text(
            wowAddon.mainLuaContentBuild(addonName)
        )
        for destRel, content in _wowAddonProjectFiles(addonName, flavour):
            (basePath / destRel).write_text(content)
        for destRel, content in PROJECT_CONTEXT_TEMPLATES:
            if destRel == Path("project") / "project.yaml":
                content = wowAddon.projectYamlContentBuild(addonName, flavour)
            (basePath / destRel).parent.mkdir(parents=True, exist_ok=True)
            (basePath / destRel).write_text(content)

    _wowAddonUpdate(basePath, dryRun)

    logger.action("initializing git repository")
    if not dryRun:
        try:
            subprocess.run(["git", "init", "-b", "main"], cwd=basePath, check=True)
            subprocess.run(["pre-commit", "install"], cwd=basePath, check=True)
            logger.done("git initialized and pre-commit hook installed")
        except Exception as e:
            logger.error(f"Could not initialize git or install pre-commit: {e}")

    logger.done(f"wow addon '{addonName}' created")
    logger.info(
        f"clone or move it into <WoW install>/{wowAddon.FLAVOURS[flavour]['folder']}"
        "/Interface/AddOns; symlinked addon folders are not loaded under Wine"
    )
    if dryRun:
        logger.info("create simulation complete: no changes were applied")


COMMANDS = ("check", "create", "migrate", "sync", "update")
LEGACY_FLAG_COMMANDS = {
    "--check": "check",
    "--create": "create",
    "-u": "update",
    "--update": "update",
    "--migrate": "migrate",
    "--sync": "sync",
}


class _ManageProjectParser(argparse.ArgumentParser):
    """Parser that reports unknown command words instead of project names."""

    def error(self, message: str) -> None:
        if "invalid choice:" in message:
            message = message.replace("invalid choice:", "Unknown command:", 1)
        super().error(message)


def commandArgvExpand(argv: list[str]) -> list[str]:
    """Normalise argv so the first token is a subcommand.

    ``manageProject update -y`` is the update command. Legacy flags such as
    ``--update`` are rewritten to that command. A directory that happens to
    share a command name can still be passed as ``./update`` or
    ``--project update``.
    """
    if not argv:
        return argv
    first = argv[0]
    if first in COMMANDS:
        return argv
    if first in LEGACY_FLAG_COMMANDS:
        return [LEGACY_FLAG_COMMANDS[first], *argv[1:]]
    return argv


def _entryCommandInject(argv: list[str]) -> list[str]:
    """Infer create/update from the createProject and updateProject scripts."""
    prog = Path(sys.argv[0]).stem
    if prog == "createProject":
        defaultCommand = "create"
    elif prog == "updateProject":
        defaultCommand = "update"
    else:
        return argv
    if not argv or argv[0] not in COMMANDS:
        argv = [defaultCommand, *argv]
    return _createProjectNameToFlag(argv)


def _createProjectNameToFlag(argv: list[str]) -> list[str]:
    """Rewrite ``create <name>`` to ``create --project <name>``."""
    if not argv or argv[0] != "create":
        return argv
    valueFlags = {"-p", "--project"}
    skipValue = False
    for index, token in enumerate(argv[1:], start=1):
        if skipValue:
            skipValue = False
            continue
        if token in valueFlags:
            skipValue = True
            continue
        if token.startswith("-"):
            continue
        return argv[:index] + ["--project", token] + argv[index + 1 :]
    return argv


def _projectOptionAdd(
    parser: argparse.ArgumentParser,
    dest: str = "projectOption",
    helpText: str = "Project directory name",
) -> None:
    """Add the first-class --project PROJECTNAME option."""
    parser.add_argument(
        "-p",
        "--project",
        dest=dest,
        metavar="PROJECTNAME",
        default=None,
        help=helpText,
    )


def _parserBuild() -> argparse.ArgumentParser:
    parser = _ManageProjectParser(
        prog="manageProject",
        description=(
            "Create, update, check or sync project scaffolding. "
            "Use commands: create, update, check, migrate, sync. "
            "create requires --project PROJECTNAME. "
            "update, check and migrate default to the current directory."
        ),
    )
    _projectOptionAdd(parser, dest="projectFlag")
    subparsers = parser.add_subparsers(
        dest="command",
        required=True,
        metavar="command",
    )

    confirmHelp = "apply the change. The default is a preview."

    createParser = subparsers.add_parser(
        "create",
        help="create a new project scaffold",
    )
    _projectOptionAdd(
        createParser,
        helpText="Project directory to create (required)",
    )
    createParser.add_argument(
        "--ui",
        action="store_true",
        help="install tkinter UI templates in the project package",
    )
    createParser.add_argument(
        "-qt",
        "--qt",
        action="store_true",
        help="install Qt UI templates in the project package",
    )
    createParser.add_argument(
        "--wow-addon",
        dest="wowAddon",
        action="store_true",
        help="create a World of Warcraft addon (Lua, .toc at the root) instead of a Python project",
    )
    createParser.add_argument(
        "--flavour",
        choices=sorted(wowAddon.FLAVOURS),
        default=wowAddon.DEFAULT_FLAVOUR,
        help="game flavour for --wow-addon: sets the .toc Interface number (default: retail)",
    )
    createParser.add_argument(
        "-y",
        "--confirm",
        dest="confirm",
        action="store_true",
        help=confirmHelp,
    )

    updateParser = subparsers.add_parser(
        "update",
        help="refresh managed files in the current project",
    )
    _projectOptionAdd(
        updateParser,
        helpText="Project directory (default: current directory)",
    )
    updateParser.add_argument(
        "--ui",
        action="store_true",
        help=argparse.SUPPRESS,
    )
    updateParser.add_argument(
        "-qt",
        "--qt",
        action="store_true",
        help=argparse.SUPPRESS,
    )
    updateParser.add_argument(
        "-y",
        "--confirm",
        dest="confirm",
        action="store_true",
        help=confirmHelp,
    )

    migrateParser = subparsers.add_parser(
        "migrate",
        help="add missing project-management structures in the current project",
    )
    _projectOptionAdd(
        migrateParser,
        helpText="Project directory (default: current directory)",
    )
    migrateParser.add_argument(
        "-y",
        "--confirm",
        dest="confirm",
        action="store_true",
        help=confirmHelp,
    )

    syncParser = subparsers.add_parser(
        "sync",
        help="sync shared instruction files to downstream repositories",
    )
    _projectOptionAdd(
        syncParser,
        helpText="Reconcile runtime in a local project instead of remote sync",
    )
    syncParser.add_argument(
        "-y",
        "--confirm",
        dest="confirm",
        action="store_true",
        help=confirmHelp,
    )
    for runtimeParser in (createParser, updateParser, syncParser):
        runtimeGroup = runtimeParser.add_mutually_exclusive_group()
        runtimeGroup.add_argument(
            "--runtime",
            dest="localRuntime",
            action="store_true",
            default=None,
            help="enable and save local ompr runtime deployment",
        )
        runtimeGroup.add_argument(
            "--no-runtime",
            dest="localRuntime",
            action="store_false",
            help="disable and save local runtime; remove managed copies after migration checks",
        )
    syncParser.add_argument(
        "--merge",
        action="store_true",
        help="create and merge conflict-free sync pull requests",
    )
    syncParser.add_argument(
        "--repo",
        nargs="?",
        const="",
        default=None,
        metavar="OWNER/REPO",
        help="sync one repository; omit value to choose from a numbered list",
    )
    syncParser.add_argument(
        "--token",
        default=None,
        help="GitHub PAT (overrides GITHUB_TOKEN)",
    )
    syncParser.add_argument(
        "--verbose",
        action="store_true",
        help="show detailed output for each repository",
    )

    checkParser = subparsers.add_parser(
        "check",
        help="validate the current project's agent-readiness",
    )
    _projectOptionAdd(
        checkParser,
        helpText="Project directory (default: current directory)",
    )
    checkParser.add_argument(
        "--strict",
        action="store_true",
        help="Treat warnings as failures",
    )
    checkParser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Show detailed validation output",
    )
    return parser


def _projectPathResolve(args, parser: argparse.ArgumentParser):
    projectOption = getattr(args, "projectOption", None)
    projectFlag = getattr(args, "projectFlag", None)
    named = [value for value in (projectOption, projectFlag) if value is not None]
    if len(set(named)) > 1:
        parser.error("Use --project only once.")
    projectNamed = named[0] if named else None
    if args.command == "create" and projectNamed is None:
        parser.error("create requires --project PROJECTNAME")
    return projectNamed


def main(argv: list[str] | None = None):

    global logger

    thisApplication = Path(__file__).stem
    setApplication(thisApplication)

    rawArgv = list(sys.argv[1:] if argv is None else argv)
    obsoleteYesReject(rawArgv)
    parsedArgv = _entryCommandInject(commandArgvExpand(rawArgv))
    parser = _parserBuild()
    args = parser.parse_args(parsedArgv)
    dryRun = not getattr(args, "confirm", False)
    projectPath = _projectPathResolve(args, parser)

    if args.command == "check":
        from myProjects.agentCheck import checkProject

        targetPath = Path(projectPath) if projectPath is not None else Path.cwd()
        return checkProject(
            targetPath,
            strict=bool(getattr(args, "strict", False)),
            verbose=bool(getattr(args, "verbose", False)),
        )

    logger = getLogger(
        includeConsole=True,
        dryRun=dryRun,
    )
    runStart()
    logger.value("OMP version", VERSION)
    logger.doing(thisApplication)
    line()

    if args.command == "sync":
        if projectPath is not None:
            if args.repo is not None or args.merge:
                parser.error(
                    "local sync --project cannot be combined with --repo or --merge"
                )
            target = Path(projectPath)
            if not target.is_dir():
                parser.error(
                    "local runtime sync requires an existing project directory"
                )
            if _projectIsCanonicalOmp(target) or wowAddon.isWowAddon(target):
                if args.localRuntime:
                    parser.error("this project role does not support --runtime")
                return 0
            runtimeReconcile(target, args.localRuntime, dryRun=dryRun, logger=logger)
            return 0
        syncAgentInstructions = _loadSyncModule()

        syncArgv = ["syncAgentInstructions.py"]
        if args.confirm:
            syncArgv.append("--confirm")
        if args.merge:
            syncArgv.append("--merge")
        if args.localRuntime is True:
            syncArgv.append("--runtime")
        elif args.localRuntime is False:
            syncArgv.append("--no-runtime")
        if args.repo is not None:
            syncArgv.append("--repo")
            if args.repo:
                syncArgv.append(args.repo)
        if args.token:
            syncArgv.extend(["--token", args.token])
        if args.verbose:
            syncArgv.append("--verbose")

        originalArgv = sys.argv
        try:
            sys.argv = syncArgv
            syncAgentInstructions.main()
        finally:
            sys.argv = originalArgv
        return

    if args.command == "migrate":
        migrateProject(projectPath or Path.cwd(), dryRun=dryRun)
        return

    if args.command == "update":
        updateProject(
            projectPath or Path.cwd(),
            dryRun=dryRun,
            includeUi=bool(getattr(args, "ui", False)),
            includeQt=bool(getattr(args, "qt", False)),
            localRuntime=args.localRuntime,
        )
        return

    if projectPath is None:
        parser.error("the following arguments are required: project")
    if getattr(args, "wowAddon", False):
        if args.localRuntime:
            parser.error("--wow-addon cannot be combined with --runtime")
        if getattr(args, "ui", False) or getattr(args, "qt", False):
            parser.error("--wow-addon cannot be combined with --ui or --qt")
        createWowAddon(projectPath, flavour=args.flavour, dryRun=dryRun)
        return
    createProject(
        projectPath,
        dryRun=dryRun,
        includeUi=bool(getattr(args, "ui", False)),
        includeQt=bool(getattr(args, "qt", False)),
        localRuntime=args.localRuntime,
    )


if __name__ == "__main__":
    main()
