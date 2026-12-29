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
