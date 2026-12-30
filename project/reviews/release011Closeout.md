# Release 0.11 closeout

## Delivered scope

The remaining 0.11 requirements are squashed onto one commit for a merge
pull request into `release/0.11`. The release includes the package rename to
`myProjects` and requirements 017, 018, 027, 033, 035, 037, 038, 039, 040,
041, 042 and 043. Requirement 025 stays ToDo for 0.12. Publishing this
release does not claim that requirement.

## Final version validation

2026-12-29, local `release/0.11` plus the uncommitted version change, final
version `0.11`, using the `ompr` Conda environment. Lua, `luac`, `luacheck`
and `stylua` came from the existing `wow` environment and were placed after
the project Python on `PATH`.

- `python -m pytest -rs`: **923 passed, no skips**.
- `ruff check .`: passed.
- `black --check .`: 93 files passed.
- `python -m myProjects.runLinter .`: 93 files passed.
- `python -m myProjects.runLinter --markup`: passed.
- `manageProject check`: zero failures, zero warnings; CLI/log version `0.11`.
- `git diff --check`: passed.
- `python -m build --sdist --wheel --no-isolation --outdir /tmp/ompr011-dist`:
  built `myprojects-0.11.tar.gz` and `myprojects-0.11-py3-none-any.whl`.
  The wheel's only version module is `myProjects/version.py`.

The first wheel build also packaged a stale nested `build/` tree. That
directory is gitignored. Removing it and building again produced the wheel
recorded above. Setuptools prints a warning that `authors` in `setup.cfg` is
ignored because it is not listed as dynamic metadata. The build still
completed.

## Not yet evidence

The seven-consumer preview, confirmed update, check and repeat update from an
isolated install of this wheel has not been run. No live consumer repository
was modified.

## Publication contract

Merge `feature/011-remaining` into `release/0.11` with a merge commit. Do not
squash or rebase that pull request. A later merge of `release/0.11` into
`main`, and the annotated `v0.11` tag on that `main` commit, wait for
approval. No downstream application repository is modified by this closeout.

## Pre-tag improvements — 2026-12-30

This section records work done after the validation above. That earlier
section stays as the record of the 923-pass run. Pull request #94 is merged.
`release/0.11` includes `0a3cfc9`, which installs the PHP and HTML formatters
in CI, and the pre-tag improvements recorded below.

### Automated acceptance

Same `ompr` environment. Lua from `wow` and the Node 22 bin were appended
after the project Python.

- `pytest -rs`: 940 passed, 0 skipped, 54.91s.
- `black --check .`: 96 files would be left unchanged.
- `ruff check .`: passed.
- `python -m myProjects.runLinter .`: 96 files passed.
- `python -m myProjects.runLinter --markup`: passed.
- `manageProject check`: 0 failures, 0 warnings, version `0.11`, logged at
  2026-12-30 10:12:00.
- `git diff --check`: passed.

The wheel was built with `python -m build --sdist --wheel --no-isolation
--outdir /tmp/ompr011-dist` while a planted `build/lib` tree contained
`STALE-BUILD-MARKER`. `myprojects-0.11-py3-none-any.whl` has 81 files. Members
include `organiseMyProjects/__init__.py` and `organiseMyProjects/logUtils.sh`.
The only version module is `myProjects/version.py`. No member is under
`build/lib`, and no text member contains the stale marker. The build removed
the `build/` directory. Setuptools still warns that `authors` in `setup.cfg`
is ignored because it is not listed as dynamic metadata.

### Consumer acceptance

Tracked regular files only, copied under `/tmp/ompr011-accept`. Untracked
files and symlinks were excluded. A fresh virtual environment installed the
wheel above. `HOME` pointed at a temporary directory. The installed
`manageProject` console script ran preview, `update -y`, check, and a repeat
`update -y`. Live consumer checkouts were not modified.

Preview left every fingerprint unchanged. Both confirmed updates exited 0.
The repeat left the fingerprint unchanged, including modification times.
Check did not change the fingerprint.

The 2026-12-22 review of 0.11a3 recorded zero failures and zero warnings.
This run records the counts below.

| Consumer | Source commit | Files | Check |
| --- | --- | --- | --- |
| organiseMyConda | `5972bc44446b2f6fdd1bb666386a87aba22c22f1` | 91 | 0 failures, 13 warnings: ENV-004 ×1, DOC-006 ×1, DOC-007 ×11 |
| OutdatedItemCleaner | `0b99c0423e3ba3af45af3f40eb9f43e5ae3d9a56` | 26 | 0 failures, 12 warnings: DOC-003 ×1, DOC-006 ×1, DOC-007 ×9, DOC-008 ×1 |
| hwfcWebsite | `b3b0c9dbc01aad718372f6eb347f0f6152e0e218` | 206 | 0 failures, 38 warnings once `php-cs-fixer` is on `PATH` |
| organiseMyVideo | `b7a617b067279be7d0cdd1c7816049461958b6a5` | 273 | 9 failures: COPY-001 ×2, DOC-002 ×7. 20 warnings |
| organiseMediaStudio | `73f04a2ffdc0ef8354a08ac583cedf51470ee60f` | 118 | 5 failures: COPY-001 ×2, DOC-002 ×3. 6 warnings |
| organiseMyPhotos | `0dbeee492579094d614a4e634f9f4d76e674e939` | 289 | 8 failures: COPY-001 ×2, DOC-002 ×4, REQ-005 ×2. 85 warnings |
| mailAgent | `7765562f6aa7717df9683d52e9e8b8ea8ca57aa5` | 226 | 4 failures: DOC-002 ×4. 6 warnings |

OutdatedItemCleaner has no Git directory of its own. The commit above is
`wowUtilities`, and the snapshot kept the 26 tracked files under the addon
prefix.

The first hwfcWebsite check exited 1 with one `LANG-001` on
`.php-cs-fixer.dist.php`. The temporary `HOME` hid
`~/.config/composer/vendor/bin`, and that directory was not on `PATH`. A
second isolated copy, with the Composer bin and the Node bin on `PATH`,
reported update, check and repeat update all exiting 0, with 0 failures and
38 warnings. The warnings are documentation-link findings.

COPY-001 names project-owned `tests/runLinter.py` and
`tests/guiNamingLinter.py` copies that update leaves in place. organiseMyPhotos
`REQ-005` names untracked `018-libraryFilingStandard.md`, which the snapshot
excluded. Two mailAgent `DOC-002` findings link to untracked
`031-folderNamingStandard.md`, also excluded. Those consumer repositories
were not edited.

### Pull requests

Pull request #92 is closed. `--latest` and `--recap` are on `release/0.11`
through pull request #94. The close comment is GitHub comment 8217563152.
Pull request #93 stays open until this alias is on `origin/release/0.11`.
The alias was absent from pull request #94. Pull request #89 stays open. Its
keyboard-focus colours are ported onto `myProjects/myStyles.css`.

### Still waiting

Validate on `0a3cfc9` succeeded:
<https://github.com/Glawster/myProjects/actions/runs/52638977784>. That run
covers the formatter install. The improvements in this section follow that
commit. A `main` merge and the annotated `v0.11` tag wait for approval.
Requirement 025 stays on 0.12.
