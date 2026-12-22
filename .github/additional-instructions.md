# Additional Agent Instructions for organiseMyProjects

## Project context

organiseMyProjects (OMPR) is the canonical shared project framework. Follow
the master development guidelines and project documentation; these notes
describe OMPR-specific decisions only. The root README is the documentation
entry point. OMPR is the master source, not a consumer: never overwrite
canonical files with downstream scaffolds.

Use the root-level `organiseMyProjects/` package. The installed package is the
default dependency of consumers. Local `ompr/` deployment is opt-in; see the
[runtime guide](../documentation/runtimeDeployment.md) and
[ADR-006](../project/adr/006-optInLocalRuntime.md). The installed linter is
authoritative; obsolete project-local copies are not part of new scaffolds.
Project-defined names use the shared camelCase rules, including Qt; externally
dictated framework names retain their exact spelling.

## Setup and verification

Use the `ompr` Conda environment and editable installation:

```bash
conda env create -f organiseMyProjectsEnvironment.yml
conda activate ompr
pip install -e ".[dev]"
```

For an existing environment, use `conda env update -f organiseMyProjectsEnvironment.yml`.
Lua is required for addon syntax acceptance. Verify all applicable checks:

```bash
pytest -rs
black --check .
ruff check .
runLinter .
runLinter --markup
manageProject check
git diff --check
python -m build
```

Run built-wheel acceptance from an isolated installation, not the checkout.
Do not claim dependency-skipped tests as release evidence.

## CLI and source layout

Use `manageProject create --project NAME`, `manageProject update`,
`manageProject migrate`, `manageProject check` and `manageProject sync`.
Mutating operations preview by default; apply only with `--confirm` or `-y`.
See the [developer guide](../documentation/developer.md) for component details.

- `organiseMyProjects/manageProject.py`: create/update/migrate and CLI dispatch.
- `organiseMyProjects/managedSources.py`: canonical managed guidance inventory.
- `organiseMyProjects/managedContent.py`: managed ownership and content merging.
- `organiseMyProjects/agentCheck.py`: read-only readiness and consistency.
- `organiseMyProjects/runLinter.py` and `guiNamingLinter.py`: installed linting.
- `organiseMyProjects/runtimeDeployment.py` and `runtimePreference.py`:
  optional local runtime ownership and deployment.
- `organiseMyProjects/logUtils.py` and `logUtils.sh`: canonical logging.
- `syncAgentInstructions.py`: remote managed guidance sync; use previews and
  explicit confirmation, never log tokens.
- `project/requirements/`: authoritative numbered records and prompts.
- `project/currentIncrement.md`: active planning and verification status.

The authoritative release version is `organiseMyProjects/version.py`; package
metadata is derived from it. Follow the [release guide](../documentation/howToRelease.md).
Historical tags `0.3` and `0.4` remain immutable OMPR-specific history. Do not
distribute that history or this repository's additional instructions to consumers.

## Shared guidance changes

Keep canonical documents in `.github/` and `documentation/`; managed guidance
is copied into package resources at wheel build time. Register newly managed
guidance in the single inventory and source distribution manifest, then test
create/update, installed-wheel and remote-role parity. Preserve project-owned
content and documented exceptions. Do not sync development guidance to live
consumer repositories without explicit acceptance and confirmation.
