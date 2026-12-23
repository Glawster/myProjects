# Requirement 043 implementation prompt

Implement requirement 043 ([Interactive entry point run separators](../features/043-interactiveEntryPointSeparators.md)).

## Goal

Let the GUI naming linter accept interactive terminal and Qt application entry
points without run separators, while keeping `LOG-SEC` separator rules for
command-line entry points.

## Mandatory outcomes

- Define and document how an interactive entry point is recognised.
- Skip the `LOG-SEC-001`, `LOG-SEC-002` and `LOG-SEC-003` checks only for
  interactive entry points.
- Keep the same checks for command-line entry points, including mixed entry
  points for the command-line branch.

## Constraints

- Keep detection deterministic and based on the AST, not on string matching in
  comments or log messages.
- Do not weaken the checks for command-line tools.

## Deliverables

- Linter change in `guiNamingLinter.py`.
- Tests for interactive, command-line and mixed entry points.
- Updated linter documentation describing the exemption rule.
