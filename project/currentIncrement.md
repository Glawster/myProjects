# Current Development Increment

## Increment

0.11a3 — managed-content parity acceptance (continuing 0.11a2)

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

Baseline GitHub Actions run 224 on 0.11a1: 733 tests passed, one Lua dependency
skip, Black passed, Ruff F402 failed, OMPR linter and readiness check did not run.
Re-run validation with the corrected code and actual dependencies; keep local
and CI evidence distinct. For REQ-031 build and install a wheel in isolation,
compare its managed guidance with source deployment, and exercise check and
role-specific sync fixtures. Add coverage for remaining managed categories
and acceptance gaps before marking REQ-031 Completed.

Local validation of 0.11a2 (2026-12-22, Python 3.12): 736 tests passed,
one skipped (Lua is unavailable locally); Black and Ruff passed, OMPR linter
passed 77 files, markup passed, readiness check reported zero failures and
warnings, and Git whitespace check passed. The initial wheel test builds directly
from the checkout, installs outside it, verifies guidance and
sync inventory for regular and WoW roles, and checks idempotence and readiness.
GitHub Actions [run 225](https://github.com/Glawster/organiseMyProjects/actions/runs/51032004075)
then passed all 737 tests (including Lua), Black, Ruff, OMPR lint and readiness
with zero failures and warnings.

0.11a3 aligns remote sync with local update's substantive-content comparison:
different valid provenance markers alone do not trigger a write. Expanded
acceptance builds a wheel from the sdist and exercises installed migrate,
dry-run update, confirmed update, check and actual sync logic with a simulated
GitHub boundary. It compares deployed guidance for regular and WoW projects,
verifies optional local runtime and stylesheet ownership, and repeats update
and sync to verify idempotence. Remote guidance sync remains instruction-only
unless runtime is explicitly requested; migrate remains context-only.

Local 0.11a3 validation: 739 tests passed, one skipped (Lua unavailable locally),
Black, Ruff, OMPR lint (77 files) and markup passed. Await CI and isolated
consumer acceptance before closing REQ-031. Broader role-aware onboarding,
environment and check/reminder improvements remain with REQ-019, 020, 032,
034 and 036.

Continue REQ-031 until source/installed and local/remote outcomes agree, then
proceed to configuration and onboarding. Final release requires pytest without
dependency skips, Black, Ruff, OMPR lint and markup, readiness check, clean diff,
isolated package acceptance, applicable consumer verification, release notes,
final version and an annotated tag on main.
