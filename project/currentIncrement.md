# Current Development Increment

## Increment

0.11

## Status

Prepared on `release/0.11`. The pre-tag improvements are on this branch.
The merge into `main` and the annotated `v0.11` tag wait for approval.

## Outcome

Pull request #94 is merged into `release/0.11`. The authoritative version is
`0.11`. Requirement 025, the repository portfolio board, stays ToDo for 0.12.

This branch adds the `organiseMyProjects` import alias, Bearer-token
redaction, the HTML `types_or` pre-commit selector, linked-worktree detection,
preservation of unmarked formatter configuration, the shared-theme keyboard
focus colours from pull request #89, and package discovery that excludes a
stale `build/` tree.

## Delivered scope

- Requirements 017, 018, 027, 033, 035, 037, 038, 039, 040, 041, 042 and 043.
- The installable package is `myProjects`. Imports of `organiseMyProjects`
  resolve to the same modules. A dependency that still requires the former
  distribution name has to be changed to `myProjects`.
- Release evidence has four parts. Diagnostic copies redact token-like
  values, Bearer tokens, and `ghp_` or `github_pat_` tokens. Application
  logging stays unchanged.
- Mutating commands preview unless `--confirm` or `-y` is set. Either flag
  alone applies the change. This repository has no cron entry or service
  unit for those commands.

## Verification

### Baseline failures

None recorded for this run.

### Regressions

None in the automated suite. The suite reported no failures.

### Automated acceptance

Run on 2026-12-30 in the `ompr` Conda environment. Lua from the `wow`
environment and the Node 22 bin were appended after the project Python.
These two status files were updated after that run.

- `pytest -rs`: 940 passed, 0 skipped, 54.91s.
- `black --check .`: 96 files would be left unchanged.
- `ruff check .`: passed.
- `python -m myProjects.runLinter .`: 96 files passed.
- `python -m myProjects.runLinter --markup`: passed.
- `manageProject check`: 0 failures, 0 warnings. The log reports version
  `0.11` at 2026-12-30 10:12:00.
- `git diff --check`: passed.
- `python -m build --sdist --wheel --no-isolation --outdir /tmp/ompr011-dist`,
  started with a planted `build/lib` tree containing `STALE-BUILD-MARKER`:
  built `myprojects-0.11.tar.gz` and `myprojects-0.11-py3-none-any.whl`.
  The wheel has 81 files. Its only version module is `myProjects/version.py`.
  It contains `organiseMyProjects/__init__.py` and
  `organiseMyProjects/logUtils.sh`. It contains no `build/lib` member and no
  stale marker. The `build/` directory was removed by the build.

### Staging or clean-room results

Isolated copies of tracked regular files, installed from that wheel, on
2026-12-30. Live checkouts were left unchanged. Preview left every fingerprint
unchanged. Confirmed `update -y` exited 0. The repeat `update -y` exited 0
and left the fingerprint unchanged. Check did not change the fingerprint.

The 2026-12-22 review of 0.11a3 recorded zero failures and zero warnings.
This run records the counts below. The full table is in
`project/reviews/release011Closeout.md`.

| Consumer | Check |
| --- | --- |
| organiseMyConda | 0 failures, 13 warnings |
| OutdatedItemCleaner | 0 failures, 12 warnings |
| hwfcWebsite | 0 failures, 38 warnings once `php-cs-fixer` is on `PATH` |
| organiseMyVideo | 9 failures, 20 warnings |
| organiseMediaStudio | 5 failures, 6 warnings |
| organiseMyPhotos | 8 failures, 85 warnings |
| mailAgent | 4 failures, 6 warnings |

The hwfcWebsite failure on the first isolated check was `LANG-001`. The
temporary `HOME` hid `~/.config/composer/vendor/bin`. With that directory on
`PATH`, update, check and the repeat update exited 0.

Pull request #92 is closed. Its `--latest` and `--recap` behaviour is on
`release/0.11`. Pull request #93 stays open until this alias is on
`origin/release/0.11`. Pull request #89 stays open. Its focus colours are in
`myProjects/myStyles.css`.

## Next

Pull request #93 can be closed once this commit is on `origin/release/0.11`.
Validate on `0a3cfc9` succeeded:
<https://github.com/Glawster/myProjects/actions/runs/52638977784>. That run
covers the formatter install. The merge into `main` and the annotated
`v0.11` tag still wait for approval. Consumer repositories stay unchanged.
