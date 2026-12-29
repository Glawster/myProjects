# ADR-007: Standalone Bash logUtils sourcing

## Status

Accepted — 2026-12-28.

## Decision

A standalone Bash script locates `logUtils.sh` with an explicit interpreter.
`OMPR_PYTHON` is the absolute path of a Python that has `myProjects`
installed. The script asks that interpreter for the package directory through
`importlib.resources.files` and sources `logUtils.sh` from it. The working
directory and the active Conda environment are not part of the lookup.

An OMP project that has opted into the local runtime keeps the 0.10 form:
`source "${applicationRoot}/ompr/logUtils.sh"`. That form applies only when a
local runtime copy is approved.

Under `set -euo pipefail`, a missing interpreter, package, file, or local
runtime prints one stderr line naming what is missing and exits non-zero. The
lookup does not use `2>/dev/null`. A script does not define stub `log_*`
functions when sourcing fails.

The `logUtils.sh` function API is unchanged. Update does not rewrite existing
consumer scripts.

## Consequences

A script in `~/bin` works from any directory once `OMPR_PYTHON` points at an
interpreter that has the package. A project script keeps using its deployed
`ompr/logUtils.sh`. A failed lookup is visible. A package that does not expose
`logUtils.sh` as a readable file fails the file check. The interpreter is not
asked to extract a temporary copy, because that copy would disappear when the
interpreter exits.

## References

- [Requirement 037](../requirements/features/037-standaloneBashLogUtilsSourcing.md)
- [ADR-005](005-deployedOmprRuntime.md)
- [ADR-006](006-optInLocalRuntime.md)
