# Configuration and onboarding acceptance

## Scope

REQ-019, REQ-020, REQ-034 and REQ-036 build on the accepted REQ-031 and
REQ-032 package/merge paths. Source and installed sdist-to-wheel tests cover
real deployment and CLI dispatch, with GitHub sync substituted only at its
network boundary. The consumer snapshots and logging isolation follow the
[earlier acceptance review](2026-12-22-installedConsumerAcceptance.md).

## Requirement evidence

| Requirement | Production path | Regression and acceptance |
| --- | --- | --- |
| 019 | Scaffold/update/check and isolated pytest/Black | One pytest authority; pytest-cov executes; missing extras, dual configuration, Python bounds, environment precedence and formatter disagreement diagnosed; actual Black 25.1.0 hook and environment produce stable output. |
| 034 | Migrate/update in both orders | Six roles/marker patterns, missing context, dry-run, repeat timestamps, explicit role and project-specific content preservation. |
| 036 | Update logging and check | Reminder presence matches DOC-003 for README, developer guide, repository instructions, nested projects and Lua commands. |
| 020 | Check documentation discovery | Missing/late section, missing guides, reference links, linked managed index, reasoned managed exclusion, external/code-example links and both instruction placeholders. |
| 032 boundary extension | Environment merge and check | Four-space sequences and quoted Python pins remain stable; nested pip items are excluded from interpreter detection. |

Configuration readers do not execute/import consumer configuration. Unsupported
interpreter expressions request review; conflicting multiple pins are rejected.
Invalid TOML and inline Black settings are preserved for owner review.
The tests provide real composition evidence in addition to boundary coverage.
The new readers have 99% combined focused line coverage; the Python 3.10 TOML
fallback is declared as a conditional dependency but not exercised on Python 3.13.

## Isolated consumers

All seven consumers passed preview (no writes), confirmed update and repeat
update (no byte or timestamp changes). Final installed check returned zero for
all consumers after the entire sibling snapshot layout existed. Early OMV/OMS
checks correctly reported unresolved cross-repository links while their sibling
snapshots had not yet been extracted; no source links were altered to hide this.

| Consumer | Tracked source commit | Final check failures | Warnings | Preview/update/repeat |
| --- | --- | --- | --- | --- |
| organiseMyConda | `8d15c3dfce98` | 0 | 11 | Pass |
| organiseMyVideo | `3d91e6ea7635` | 0 | 18 | Pass |
| organiseMediaStudio | `73f04a2ffdc0` | 0 | 4 | Pass |
| organiseMyPhotos | `0dbeee492579` | 0 | 83 | Pass |
| mailAgent | `73e15656357d` | 0 | 4 | Pass |
| hwfcWebsite | `b3b0c9dbc01a` | 0 | 36 | Pass |
| OutdatedItemCleaner | `97490550be87` | 0 | 10 | Pass |

Warnings are expected consumer-owned adoption findings, including missing guide
links, scaffold instructions, dual pytest/environment configuration, Python
constraint disagreement and potential formatter mismatch. Existing requirement
section warnings remain visible too. Current mailAgent metadata already defines
its dev extra and has resolved some historical findings; regressions reproduce
the original cases while its current snapshot reports actual remaining issues.

README, additional instructions, source code, hosting/schema exceptions and
requirement records were preserved. Prompt-index changes remain confined to
managed prompt-index markers. Python metadata receives only the missing Black
target (Photos); legacy environment files coexist unchanged when a named file
is selected. YAML receives only a missing role/runtime preference where needed.
No tracked files were removed. The addon receives no Python package/runtime.

## Boundaries and suite impact

No consumer application commands, media scans, mail access, production updates
or live remote sync ran. The scope is OMPR scaffolding/checking acceptance, not
consumer-domain release acceptance. OMS, OMV and OMP domain source remains
unchanged; owner-authored configuration follow-up stays with those projects.
Final OMPR verification and CI status are recorded in currentIncrement.md.
