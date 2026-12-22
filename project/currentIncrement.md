# Current Development Increment

## Increment

0.11a5 — interpreter constraint preservation

## Status

InProgress

## Outcome

Deliver 0.11 as a reliable, multi-language project framework incorporating
consumer-project feedback before distributing new managed standards.

## Active scope

- Fix the baseline Ruff F402 shadowing error and provision Lua in CI and the
  development environment.
- Register REQ-038–041, include REQ-017–020 in the release plan, and reconcile
  contradictory master and OMPR-specific guidance.
- Begin [REQ-031](requirements/features/031-installedManagedContentParity.md):
  unify source/installed guidance inventory and package resources, remove stale
  template references, and verify role-aware local and remote deployment.
- Keep all work on the agreed `release/0.11` branch; do not change production or
  deploy to live consumer repositories during this increment.

## Prioritised delivery plan

| Order | Work | Requirements |
| --- | --- | --- |
| 1 | Clean baseline and scope reconciliation | Baseline; 038–041 capture |
| 2 | Managed guidance inventory and installed wheel | 031 |
| 3 | Role-aware onboarding, environments and consistent checks | 019, 020, 032, 034, 036 |
| 4 | Linter fixes, standalone Bash logging and multi-language tooling | 018, 033, 037, 038, 039 |
| 5 | Requirements, release, security and persisted identifier governance | 017, 035, 040, 041 |
| 6 | List editing standard and shared keyboard focus contrast | 027; draft PR #89 |
| 7 | Consumer-project acceptance and release preparation | All agreed 0.11 scope |

REQ-025 (myProjects) moves to 0.12 to keep 0.11 focused on reliability;
its existing ToDo status and acceptance criteria remain unchanged.

Allocate distinct alpha versions after checking local/remote branches and tags.
Complete each requirement only when its specification, index and evidence agree.

## Consumer acceptance matrix

| Project | Representative acceptance |
| --- | --- |
| organiseMyProjects | Self-conformance, installed wheel and managed inventory |
| organiseMyConda | Python pin preservation, onboarding, installed update/check |
| organiseMyVideo | Dry-run safety, companion media/metadata alignment, temporary-path tests |
| organiseMediaStudio (mediaStudio) | Headless shared media services, project-specific Conda environment, version metadata and isolated installation |
| organiseMyPhotos | Suite impact and media-service compatibility |
| mailAgent | Textual styling, list editing, external overrides and test configuration |
| hwfcWebsite | PHP/HTML convergence, CLI safety, schema and security acceptance |
| NIWFF website | Language-aware formatting, release guidance and project-specific hosting |
| linuxMigration | Bash logging from unrelated directories, external dependencies and scripts |
| WoW addon projects | Lua compilation, role-specific guidance and absence of Python scaffolding |

Use isolated fixtures/checkouts. For each applicable consumer, preview update,
review managed changes, apply, check, run project verification, repeat update
and confirm idempotence and preservation of project-owned content. Do not run
tests against real media stores or production data. Review consumer-specific
instructions before adoption; do not copy them into shared templates.

## Verification and next action

REQ-031 package and sync implementation passed 0.11a3 CI
[run 226](https://github.com/Glawster/organiseMyProjects/actions/runs/51044505770).
0.11a4 validation: 740 tests passed with no skips using the OMPR Conda Python
and the existing WoW Lua interpreter; Black, Ruff, OMPR linter (77 files),
markup, readiness (zero failures/warnings) and Git whitespace checks passed.
The wheel subprocess now also isolates logging from the developer home.

REQ-031 is Completed: 0.11a3 CI run 226 passed and all seven requested
consumer snapshots passed installed update/check, dry-run safety, repeat update,
source parity and ownership review. See
[consumer acceptance](reviews/2026-12-22-installedConsumerAcceptance.md).

REQ-032 is Completed. Environment merging retains explicit interpreter pins,
including ones outside an older managed block, preserves comments and nested pip
items, rejects ambiguous multiple pins, and repeats without writes. Boundary and
update-path regression tests pass. 0.11a5 validation: 753 tests passed without
skips; Black, Ruff, lint, markup, readiness and whitespace checks passed.

Next delivery order: REQ-019, REQ-034, REQ-036, REQ-020.
Keep future configuration findings distinct from accepted managed-guidance parity.
Develop in `/tmp/ompr-011-development` on release/0.11; the original checkout
has unrelated local edits and is deliberately preserved. Final release requires pytest without
dependency skips, Black, Ruff, OMPR lint and markup, readiness check, clean diff,
isolated package acceptance, applicable consumer verification, release notes,
final version and an annotated tag on main.
