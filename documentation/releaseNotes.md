# Release notes

## 0.11 — 2026-12-29

- Final release of the 0.11 development builds. The installable package is
  `myProjects`. Requirement 025, the repository portfolio board, stays ToDo
  for 0.12.
- `organiseMyProjects` remains an import alias of `myProjects`. Existing
  imports and `python -m organiseMyProjects.<command>` load the same modules.
  `logUtils.sh` is packaged under the former name for scripts that locate the
  directory without importing. The distribution name is `myProjects`. A
  dependency that still requires `organiseMyProjects`, including
  `organiseMyProjects @ git+https://github.com/Glawster/myProjects.git`, has
  to be changed to `myProjects`. Remove the alias once no consumer imports
  the former name.
- Release evidence has four parts: baseline failures, regressions, automated
  acceptance, and staging or clean-room results. A baseline failure stays
  visible until it is fixed or an explicit approved exception records why it
  remains. A skipped dependency test is reported by `pytest -rs` and is not
  release evidence. `diagnosticRedact` replaces token-like assignment values,
  `Bearer` tokens, and `ghp_` or `github_pat_` tokens with `[redacted]`
  before a diagnostic copy is written. Application logging stays unchanged.
- Mutating commands preview unless `--confirm` or `-y` is set. Accept
  both `--confirm` and its short form `-y`. Either one alone applies the
  change. Read-only commands do not ask. `--yes` is rejected
  and the message names `--confirm` or `-y`. `manageProject` create,
  update, migrate and sync, `myBoard` move, create and edit, and
  `syncAgentInstructions` follow that contract. A generated application
  entry point accepts `-y` as well as `--confirm`. A standard save in the
  TUI or a Qt frame still writes without a CLI flag. This repository has
  no cron entry or service unit for those commands. No crontab or service
  unit was edited.
- A repository that tracks PHP or HTML receives PHP CS Fixer and
  js-beautify. Python stays on Black and Ruff. A Python-only project and a
  WoW addon receive neither tool. The HTML hook is installed before the PHP
  hook, and the hook records the version read from the installed tool.
  The HTML hook uses `types_or` when both HTML and PHP templates are present,
  because pre-commit `types` requires every listed type on the same file.
  An existing `.php-cs-fixer.dist.php` or `.jsbeautifyrc` with no deployment
  marker is left unchanged. A linked Git worktree is detected from its
  `.git` file, and untracked files there do not opt the repository in.
  `manageProject check` reports a missing `php`, `php-cs-fixer` or
  `js-beautify` and does not install the tool or edit sources. A bulk format
  stays in its own commit, recorded in the project-owned file
  `.git-blame-ignore-revs`.
- Keyboard focus on a shared-theme button uses a pale amber surface, dark
  text, and an outline. Hover keeps the lighter accent. The button stays one
  row high.
- Package discovery includes only `myProjects` and the `organiseMyProjects`
  alias. A leftover `build/` directory is removed at the start of the build.
- A standard save in the TUI or a Qt frame proceeds without a CLI
  `--confirm` flag. Delete, remove and move still ask in the interface.
  CLI `move`, `create` and `edit` stay a dry-run until `--confirm`.
- The list-editing guide is managed guidance. Agents read it before
  implementing or reviewing a list or table. `UI-001` reports a Textual
  screen that shows a `DataTable` or `ListView` and defines no key bindings.
  Check rule `DOC-009` reports a missing or stale copy of the guide.
- A persisted identifier keeps its spelling only as an entry in
  `project/legacyIdentifiers.md`. `identifierPrefer` reads the canonical key
  when both keys exist and the legacy key otherwise. A new write emits the
  canonical key. An interrupted migration restores the backup. Check rule
  `ID-001` fails when a marked identifier has no register entry. Onboarding
  leaves an existing register unchanged.
- The managed release guide no longer carries this repository's version file
  or release history. A project records its version source in
  `.github/additional-instructions.md`. A release that changes a mutating
  command flag records the scheduler migration and checks it in staging.
- A standalone Bash script sets `OMPR_PYTHON` to an interpreter that has
  `myProjects` installed and sources `logUtils.sh` from that package.
  An opted-in project still sources `${applicationRoot}/ompr/logUtils.sh`. A
  missed lookup prints one stderr line naming the missing dependency and exits
  non-zero.
- `manageProject check` reports `COPY-001` while `tests/runLinter.py` or
  `tests/guiNamingLinter.py` exists. Update removes an unmodified copy or a
  script that only calls the installed linter. A project-owned script stays
  in place, and the finding stays with it.
- An interactive entry point does not need `runStart()` or `line()` around the
  application. The linter treats `Something().run()`, Qt `exec()` / `exec_()`,
  and `logUtils.interactiveEntry()` as that hand-off. A command-line branch in
  the same function still needs the separators.
- `runLinter` accepts method names that a listed external base class requires,
  including `HTMLParser` handlers and `BaseHTTPRequestHandler.do_GET`. A
  snake_case method on a project class is still reported. `--verbose` names
  the external base that allowed a method.
- The requirements guide keeps a number when a non-conforming name is
  corrected, refers to requirements in prose as `REQ-nnn`, and keeps external
  prefixes out of filenames, headings and index IDs. Example rows are code, so
  a link check of the guide reports no broken links.
- `agentSessions --latest` shows the last 10 days of work by repository, with one
  row per agent; `--days N` changes the window. `--recap`
  adds the recap Claude or Grok recorded for each listed session, shown in a pager.
- Installed wheels contain the same role-aware managed guidance as source
  deployments and remote sync. Update and sync avoid provenance-only rewrites.
- Environment merges preserve explicit Python pins and sequence style. Update
  selects the project-specific environment while retaining sole legacy files.
- New Python scaffolds use one pytest authority, include pytest-cov, and pin
  Black consistently with pre-commit. Readiness checks report configuration
  disagreement; update offers only a missing Black target.
- Migrate and update share role-aware, missing-only project context seeding.
  Setup reminders use the same condition as DOC-003.
- Readiness checks report missing Documentation navigation and unfinished
  project instructions, with documented managed-guide index/exclusion support.

## 0.10 — 2026-11-22

- Final release incorporating the validated 0.10 development builds, including
  agent account availability, runtime infrastructure, branch/version reporting,
  WoW addon projects and optional local runtime deployment.
- Requirements 025 (repository portfolio) and 027 (list editing standard) remain
  ToDo and are planned for 0.11; they are not claimed as delivered in 0.10.

- Requirement 002, runtime infrastructure synchronisation, is reviewed and
  complete. Existing-consumer migration guidance now explicitly requires an
  isolated installation check before removing the toolkit runtime dependency.
- Requirement 024, requirement board branch versions, shows unmerged local and
  remote-only `origin/*` branch/version pairs in both `myBoard list` and the
  Textual Git panel, with the current branch first and duplicate refs hidden.
  Missing or unreadable version metadata is shown as unavailable; discovery
  leaves Git refs and the checkout unchanged.
- Local `ompr/` deployment is now opt-in: create/update use saved `localRuntime`
  in `project/project.yaml`, defaulting to false. `--runtime` enables deployment;
  `--no-runtime` backs up and removes managed copies after migration checks.
  Default scaffolds use the installed canonical toolkit dependency. Opted-in
  scaffolds bundle Python/Bash logging and source-release metadata instead.
- Updates preserve application code and packaging, report migration work and
  refuse unowned or symlink runtime destinations. Add `--runtime` to repository
  or batch sync to include an atomic runtime update with explicit file modes.
- OMPR/`ompr` means myProjects; OMP means organiseMyPhotos. Canonical
  runtime sources remain inside `myProjects/`. See the
  [deployment guide](runtimeDeployment.md).
- The agent instructions add a Naming Standard: project-defined names and config
  keys use camelCase unless an external package, protocol or format defines them.
- `runLinter` accepts `API`, `IDs`, `TV` and `XML` in logging messages, so
  messages such as `skipping TV merge with conflicting provider IDs` no longer
  need the acronyms lowercased. See [Linter](linter.md).

### WoW addon projects

- New `wow-addon` project role. `manageProject create --wow-addon --flavour
  retail|classic|forever` creates a Lua addon with its `.toc` and Lua at the
  repository root, luacheck and StyLua pre-commit hooks, `.pkgmeta`, a `wow`
  Conda environment file and the shared agent and project files, without the
  Python package, `pyproject.toml` or `ompr/` runtime.
- `manageProject update` detects an addon by the `.toc` at its root and
  refreshes only the addon's managed files.
- New managed guide `documentation/wowAddon.md`, which `sync` sends only to
  repositories with a root `.toc`.

## 0.10a2 — 2026-10-31

### Agent account availability

- `agentSessions --usage` displays remaining account capacity for Claude, Codex,
  Grok and Copilot, grouped by agent with separate quota windows and local reset
  times. Missing data, missing CLIs and unauthenticated accounts have distinct
  statuses. Provider failures do not hide the other accounts.
- Claude availability uses its built-in `/usage` terminal display; unsupported
  or ambiguous displays remain unknown. Codex, Grok and Copilot use their CLI
  account protocols without model requests or direct credential extraction.
- Copilot premium interactions appear first. Unlimited chat and completions show
  `UNLIMITED` instead of a misleading `100%` beside exhausted premium capacity.

### Session resumption

- Resume commands use Codex `--ask-for-approval never`, Claude
  `--permission-mode auto`, Grok `--permission-mode dontAsk`, and
  Copilot `--allow-all-tools`. Grok denies actions that would need approval;
  Codex retains its configured sandbox. Copilot path/URL permissions still apply.
- Help and manual resume examples include the same flags.
- See [Agent sessions](agentSessions.md) for provider details and limitations.

## 0.9.1 — 2026-10-26

Bug-fix release for 0.9's project scaffold.

### Scaffold index files

- `manageProject create` and `manageProject migrate` create
  `project/requirements/requirementsIndex.md` and `project/adr/adrIndex.md`
  directly. They previously wrote the old `README.md` index names, which a
  confirmed run then removed again, so `migrate`'s dry run listed files it
  would not leave behind.
- `migrate` does not create a new index while a legacy `README.md` or
  `folderIndex.md` index is waiting to be renamed, so the rename keeps its rows.
- The scaffolded project README links to the new index files.

## 0.9 — 2026-10-26

OMP 0.9 adds the `myBoard` requirement board and the `agentSessions` command,
makes `runLinter` report and exit like pytest, and gives every development
branch its own alpha version.

### Requirement board

- New `myBoard` command: shows the requirements of the project it is run from
  in Backlog, ToDo, InProgress and Completed columns.
- `myBoard move` updates the requirement record, `requirementsIndex.md` and
  `project/currentIncrement.md` together. Without `--confirm` it only reports
  the files it would change.
- `myBoard edit NUMBER` replaces a requirement's title, index description or
  prose sections and keeps the index and increment in step (requirement 023).
  Values that would break the index are refused, and a section the record
  does not have yet is added in template order.
- Only one card is selected at a time. A right click selects a card; a left
  click or Enter opens it.
- An open requirement shows its linked branch, that branch's commits and each
  changed file. Checks, `runLinter` and pytest (`p`) run on request, and pytest
  failures that name the requirement's files are listed on its card.
- Command errors are logged as errors.
- See [Requirement board](myBoard.md).

### Agent sessions

- New `agentSessions` command, moved from linuxMigration: lists local Codex,
  Claude, Grok and Copilot sessions for the current directory, with titles.
  Session stores are never edited.
- `--resume` picks a session from a menu and resumes it in its own directory.
- `--claude`, `--codex`, `--copilot` and `--grok` list only those agents'
  sessions, from every directory; the flags combine. `--all`, `--history` and
  `--search` widen or narrow the listing.
- The DIRECTORY column shows only the folder name.
- See [Agent sessions](agentSessions.md).

### runLinter reporting

- `runLinter` reports pytest-style: relative `path:line:` locations, a stable
  rule identifier and rule-specific message for every finding, per-file
  `PASSED`/`FAILED` progress and a closing summary line.
- **Exit status now reflects the result:** `0` clean, `1` findings, `2` invalid
  invocation or unusable target, `5` nothing linted. Previously `runLinter`
  always exited `0`, so pre-commit hooks and CI jobs that run it will now fail
  on existing findings. Run `runLinter` in each project and fix or review its
  findings before upgrading.
- See [the linter guide](linter.md#output-and-exit-status).

### List editing interaction

- New [list editing interaction](listEditingInteraction.md) standard for list-
  and table-driven applications: list-first editing, consistent single-key
  actions (`a` add, `e` edit, `d` delete, `Enter`, `Esc`, `Space`), choosing
  known values instead of retyping them, confirmation for destructive actions,
  internally scrolling tables and discoverable key bindings.
- Requirement 027 covers deploying the guide through manageProject and adding
  reliable static checks.

### Release process

- Every development branch takes its own alpha version, one that no tag or
  other branch holds, so a version always identifies one branch's work.
- Each branch's work is tagged with its alpha version (`v0.9a4`) when it is
  integrated, with the pull request in the tag message.
- Projects without release branches record that exception in
  `.github/additional-instructions.md`; numbering and tagging still apply.
- See the [release guide](howToRelease.md).

### Other changes

- A shared Textual style mockup command, `styleMockup`, renders the canonical
  stylesheet to a reproducible SVG.
- Import-time patch installation is removed from the package; the behaviour
  now lives in the modules that own it.

## 0.8 — 2026-10-17

OMP 0.8 centralises downstream linting, distinguishes repository and project
roots, and provides shared Textual styling.

### Linting and logging

- Downstream projects use the installed OMP linter. Updates remove recognised
  obsolete local linter copies while preserving custom implementations.
- Naming checks accept digit-aware names, approved proper names and acronyms,
  and framework-required Textual hooks.
- Spelling checks ignore docstrings; documentation checks ignore generated
  cache directories.
- Entry-point logging checks validate run markers and section separators.
  `runLinter` reports its OMP version at startup, and `logUtils.line()` provides
  a shared section separator.

### Repository checks

- Git-aware discovery resolves repository-owned entry points against the
  repository root while retaining the selected project root for local checks.
- Diagnostics identify both roots when they differ or verbose output is used.
- Non-Git projects and systems without Git use a deterministic fallback.

### Shared styling and guidance

- The packaged `myStyles.css` supplies the shared palette and one-row Textual
  buttons with consistent borders, padding and semantic colours.
- Opt-in horizontal button groups provide equal sizing and consistent gaps.
- Theme deployment supports provenance checks, previews and idempotent updates,
  preserves custom themes and exempts `clannEolas`.
- See [Shared TUI Styling](tuiStyling.md) for adoption and
  [Agent Implementation Workflow](agentImplementationWorkflow.md) for delivery
  guidance. The optional development dependencies include Textual for rendering
  tests.

## 0.7

OMP 0.7 improves default `runLinter` discovery for root-package repositories
and relaxes class-method and private-constant naming.

### Linter discovery

- With no CLI targets, `runLinter` inspects `pyproject.toml` packaging
  configuration, then a package directory matching the repository name, then
  `src/`, `ui/`, `qt/` and `tests/`.
- It does not lint the whole repository merely because `src/` is absent.
- `.` is used only when no plausible source directory exists.
- Duplicate discoveries are collapsed. Explicit targets still override
  discovery.

### Commands

- `manageProject` uses commands: `create`, `update`, `check`, `migrate` and
  `sync`.
- `manageProject update -y` updates the current project; it does not create a
  directory named `update`.
- `create` requires `--project PROJECTNAME`.
- `update`, `check` and `migrate` default to the current directory; pass
  `--project PROJECTNAME` to target another directory.
- Legacy flags such as `--update` and `--check` still map to those commands.

### Naming

- Class methods may use action-only names such as `Project.update()`.
- Module-level functions still require `domainAction`.
- Nested or local helpers may use ordinary descriptive names and are not
  required to use `domainAction`.
- Private constants such as `_MAX_RETRIES` are accepted.

## 0.6

OMP 0.6 aligns generated project structure with the standards OMP distributes
and makes established-project updates policy-driven.

### Project scaffold

- New OMP Python projects use a root-level Python package named after the
  project rather than a generic `src/` directory.
- A root-level `main.py` is no longer part of the standard scaffold; executable
  entry points are role-dependent and live in or point into the project
  package.
- New projects are packaged through `pyproject.toml` and use a project-specific
  camelCase Conda environment file with an editable-install development
  workflow.
- The generated project-management, documentation and test structure matches
  `documentation/repositoryLayout.md`.

### Managed-file migration

- Deterministic migration covers managed path relocations as well as filename
  renames.
- The 0.5 to 0.6 migration covers the managed guides moved from `.github/` to
  `documentation/`, including repository layout, requirements management and
  release guidance.
- Obsolete legacy copies may be removed only when OMP can establish that the
  file is OMP-managed; ambiguous or user-owned files are preserved.
- Dry-run output, explicit relocation logging and idempotent reruns are required
  behaviours.

### Project-role-aware updates

- Every file `createProject` can deploy has exactly one ownership policy:
  managed overwrite, managed-block merge, or project-owned missing-only.
- Pytest, pre-commit, editor, environment and dependency files keep
  project-owned content and merge only the marked `OMP-MANAGED` block.
- Dry-run update output says `would create` or `would update` and ends with
  an unambiguous simulation summary.

### Adoption

Existing project application layouts are not automatically reorganised merely
to adopt 0.6. Ordinary update does not blindly move existing `src/` application
code. Managed-file path cleanup is limited to files whose OMP ownership can be
established safely.

See requirement 003 for the governing 0.6 scaffold and migration behaviour.

## 0.5

OMP 0.5 strengthens safe project updates, portable agent context and repository
validation while reducing documentation and managed-file churn.

### Project management

- `manageProject` supports create, update, migrate, sync and read-only check
  workflows with safe preview behavior and `--confirm` for applied changes.
- Project-role detection recognizes standalone applications, packaged CLIs and
  libraries using `main.py`, `pyproject.toml`, `setup.cfg`, `setup.py` and
  `src/` markers. OMP itself is identified as a packaged CLI.
- Project updates preserve project-owned application structure and perform only
  narrow, deterministic legacy filename migrations.
- Updating the canonical OMP repository is a deliberate no-op, preventing
  downstream scaffolds such as copied linter modules or generic configuration
  from being applied over their source repository.
- Managed files are updated only when substantive content changes. OMP release
  markers alone do not cause rewrites, and repeated managed headers are
  normalized to one marker.

### Agent and documentation portability

- `AGENTS.md` provides a vendor-neutral entry point, with lightweight Copilot
  and Claude compatibility pointers.
- Managed repository-layout, requirements-management, testing and release
  guides give downstream projects the same baseline.
- `manageProject --check` validates agent entry points, documentation links,
  current-increment consistency and requirements/ADR relationships.
- `project/currentIncrement.md` is the sole transient implementation-status
  record. Requirements retain durable obligations and lifecycle state; ADRs own
  decisions, documentation owns durable behavior, tests own executable evidence
  and Git owns delivery history.

### Linting and naming

- Python test filenames use `test_camelCaseName.py`.
- The Python linter understands test context instead of applying production
  naming rules blindly. It exempts dunder methods, pytest fixtures, required
  framework overrides, private test helpers and `_PascalCase` test doubles.
- Module-level function spacing remains enforced without requiring blank lines
  inside method bodies.
- Markup checking and automatic fixes are available through `runLinter
  --markup`, `runLinter --markup --fix` and `fixMarkup`.

### Logging

- Python and Bash logs use fixed four-character levels such as `[INFO]`,
  `[WARN]` and `[ERRO]`.
- `manageProject` logs the running OMP version, including during `--check`.
- Semantic progress logging distinguishes safe previews from applied actions.

### OMP 0.5 adoption

Existing projects do not need to rewrite historical requirements or other
documents solely to adopt 0.5. Run an update preview, inspect the proposed
managed changes, apply with `--confirm`, and then run `manageProject --check`.
