# 043: Interactive entry point run separators

## Status

Completed

## Outcome

As a user launching an interactive terminal or Qt application, I need the
application to own the screen without run separators printed before and after
it, while command-line runs keep the framed output that the naming linter
requires.

## Context

The GUI naming linter's `LOG-SEC` rules require `runStart()`, a `line()` after
the application header, and a `line()` before the final summary in `main()` and
other application entry points. Those separators are written to stdout and to
the application log.

A Textual or Qt application takes over the terminal once it starts. Separators
printed before it starts and after it exits appear as stray text around the UI
and add nothing for a user. Consuming projects such as organiseMyConda have
therefore dropped the separators from the interactive path, which now fails
the linter on every commit.

## Scope

- Recognise an entry point that hands control to an interactive application as
  an interactive entry point. The first version may accept an explicit marker
  or a detectable launch call; the chosen rule must be documented.
- For interactive entry points, do not require `runStart()` or the `LOG-SEC`
  separators, but keep the application log header and final summary logging.
- Keep the `LOG-SEC` rules unchanged for command-line entry points, including a
  command that prints a report from the same `main()`.

## Out of scope

- Changing the separator rules for command-line tools.
- Changing how `logUtils` writes separators to stdout and the log.

## Acceptance criteria

1. Given an interactive entry point with no separators before or after the
   application starts, when the naming linter runs, then no `LOG-SEC` finding is
   reported for that entry point.
2. Given a command-line entry point that omits `runStart()` or the header
   separator, when the naming linter runs, then the `LOG-SEC` findings are still
   reported.
3. Given an entry point that mixes a command-line branch and an interactive
   branch, when the linter runs, then the command-line branch keeps its
   separators and the interactive branch is exempt.

## Dependencies and decisions

- Builds on requirement 010, which made the installed package the authoritative
  linter.
- Requirement 042 covers write defaults in interactive UIs; this requirement
  covers only the linter's output framing.

## Verification

- Add linter tests for an interactive entry point, a command-line entry point,
  and a mixed entry point.
- Run the linter on organiseMyConda `main.py` with the TUI path and confirm no
  finding is reported.

## Change history

- 2026-11-26: created from organiseMyConda commit hook failures after the TUI
  launch was made quiet.
- 2026-12-28: accepted in 0.11a13. A `Something().run()`, Qt `exec`/`exec_()`,
  or `interactiveEntry()` call makes that region interactive. The command-line
  branch of a mixed entry point still needs separators.
