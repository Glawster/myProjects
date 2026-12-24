# Current Development Increment

## Increment

0.11a11 — package rename to myProjects

## Status

InProgress

## Outcome

Complete the requested reliability sequence on release/0.11: REQ-031, REQ-032,
REQ-019, REQ-034, REQ-036 and REQ-020. Their records and index are Completed.
Other 0.11 requirements remain separate backlog obligations.

## Delivered scope

- REQ-031: sdist/wheel and source/local/remote managed guidance parity,
  accepted against seven isolated consumers after 0.11a3 CI run 226 passed.
- REQ-032: explicit Python pins, comments and dependency sequence style survive
  managed merge; conflicting multiple pins fail without rewriting the file.
- REQ-019: one pytest authority, selected environment, coverage dependencies,
  matching Black hook/dependency pins and static configuration diagnostics.
- REQ-034: shared role-aware missing context seeding without replacing explicit
  roles, hosting, verification, architecture or schema exceptions.
- REQ-036: setup reminders follow the same predicate as DOC-003.
- REQ-020: guide navigation and placeholder instruction diagnostics, with
  documented managed-guide index and reasoned-exclusion semantics.
- 0.11a8: `GUI-003` requires camelCase Qt widget names and the Qt templates
  follow it; guidance makes the pip-installed package the default and asks for a
  stated reason as well as `--runtime` for a local `ompr/` copy; requirements 042
  and 043 are added to the backlog.
- 0.11a9: the Black hook, development pin and scaffolds move together from
  25.1.0 to 26.10.1, the newest release that still supports Python 3.10.
- 0.11a10: `agentSessions --latest` lists each agent's newest session per
  location; `--recap` adds each session's recorded recap.
- 0.11a11: the package is renamed to myProjects with an organiseMyProjects
  compatibility alias; consumers migrate one repository at a time.

## Verification

0.11a4 passed 740 tests without skips and CI run 227; 0.11a5 passed 753
without skips and CI run 228. Final 0.11a6 validation passed 815 tests without
skips, Black 25.1.0, Ruff, OMPR lint (82 files), markup and whitespace checks.
Readiness reported zero failures and warnings. The sdist-derived final wheel
installed cleanly with no broken requirements and passed repeated acceptance
against all seven consumer snapshots. The new configuration/documentation
modules have 99% combined line coverage (100% and 99% respectively); Python
3.10's conditional TOML import is not exercised by local Python 3.13.
0.11a6 CI run 229 passed 814 tests but exposed one isolated runtime test failure
on Python 3.10: importing logging helpers eagerly loaded the toolkit's TOML
reader even in a deliberate no-dependencies installation. 0.11a7 defers TOML
imports until configuration is read and forces both readers unavailable in the
runtime regression on every interpreter. The local 0.11a7 suite passes 815 tests without skips; the rebuilt wheel passes
all seven consumer repeat-update/check snapshots and dependency validation.
Black, Ruff, OMPR lint, markup, readiness and whitespace checks pass. Await
0.11a7 CI before handoff.

Black 25.1.0 matched the existing hook and was pinned in development metadata
until 0.11a9 moved both to 26.10.1.
Two pre-existing files needed formatting alignment with that declared version.
The installed newer Black in the user's Conda environment was not changed.
The pinned formatter and real hook agree on a temporary scaffold. Pytest coverage
runs in the isolated environment. Lua is provided by the existing WoW environment.

See [initial consumer acceptance](reviews/2026-12-22-installedConsumerAcceptance.md)
and [configuration/onboarding acceptance](reviews/2026-12-22-configurationAcceptance.md).
Consumer application code and production data were not executed or changed.
New readiness warnings identify consumer-owned follow-up; they are not hidden
by requirement completion.

## Working copy and safety

Development is in `/tmp/ompr-011-development`, on release/0.11. The original
checkout was seven commits behind and contained unrelated local edits; it is
preserved. Consumer snapshots use tracked regular files only, excluding symlinks
and untracked data. All acceptance writes and CLI logs remain under `/tmp`.
No live sync, production deployment, main merge or release tagging is authorised.

## Next

Inspect 0.11a9 CI after push. Remaining 0.11 work follows the earlier delivery plan: linter/Bash/multi-language tooling
(018, 033, 037–039), governance (017, 035, 040, 041), and UI interaction (027).
REQ-025 remains deferred to 0.12. Final release and tags require user approval.
