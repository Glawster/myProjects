# Current Development Increment

## Increment

0.11

## Status

Ready for merge into `release/0.11`

## Outcome

The remaining 0.11 requirements are in one commit on `feature/011-remaining`.
The authoritative version is `0.11`. Requirement 025, the repository
portfolio board, stays ToDo for 0.12.

## Delivered scope

- Requirements 017, 018, 027, 033, 035, 037, 038, 039, 040, 041, 042 and 043.
- The installable package is `myProjects`.
- Release evidence has four parts. Diagnostic copies redact token-like
  values. Application logging stays unchanged.
- Mutating commands preview unless `--confirm` or `-y` is set. Either flag
  alone applies the change. This repository has no cron entry or service
  unit for those commands.

## Verification

### Baseline failures

None recorded for this run. `black --check .` passes, including the nine
files that previously needed reflow after the package rename.

### Regressions

None. The suite reported no failures.

### Automated acceptance

Run in the `ompr` Conda environment, with Lua from the `wow` environment on
`PATH` after the project Python:

- `pytest -rs`: 923 passed, 0 skipped.
- `black --check .`: passed, 93 files.
- `ruff check .`: passed.
- `python -m myProjects.runLinter .`: 93 files passed.
- `python -m myProjects.runLinter --markup`: passed.
- `manageProject check`: 0 failures, 0 warnings. The log reports version
  `0.11`.
- `git diff --check`: passed before this release record.
- `python -m build --sdist --wheel --no-isolation`: built
  `myprojects-0.11.tar.gz` and `myprojects-0.11-py3-none-any.whl` after the
  stale `build/` directory was removed. The wheel contains
  `myProjects/version.py` and does not contain an `organiseMyProjects`
  package.

### Staging or clean-room results

The seven-consumer update and check, from an isolated install of this wheel,
has not been run. A clean Git status is not that evidence.

## Next

Merge this branch into `release/0.11` with a merge commit. A `main` merge and
the annotated `v0.11` tag wait for approval. The isolated seven-consumer
acceptance is still outstanding.
