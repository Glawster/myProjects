# 042: UI write mode enabled by default

## Status

Completed

## Outcome

As a user working in interactive interfaces, I need write operations to be
enabled by default in TUI and Qt UI workflows so that I can perform normal edit
actions without supplying a CLI `--confirm` flag.

## Context

Current safety gating relies on `--confirm` in CLI-oriented flows. In
interactive UI sessions (Textual TUI and Qt UI), users are already in an
explicit, stateful editing context with direct action intent. Requiring
`--confirm` for those interfaces adds friction and makes write-capable UI flows
 inconsistent with expected interactive behaviour.

## Scope

- Enable write-capable behaviour by default when commands are executed through
  TUI interfaces.
- Enable write-capable behaviour by default when commands are executed through
  Qt UI interfaces.
- Keep explicit per-action confirmation for destructive operations where already
  required by UI interaction standards.
- Keep non-UI/CLI confirmation semantics unchanged unless explicitly requested
  by a separate requirement.

## Out of scope

- Removing safety checks for destructive actions inside UI flows.
- Changing default confirmation behaviour for non-interactive CLI usage.

## Acceptance criteria

1. Given a user runs a write-capable action from the TUI, when they submit a
   standard edit/save operation, then it proceeds without requiring a global
   CLI `--confirm` flag.
2. Given a user runs a write-capable action from the Qt UI, when they submit a
   standard edit/save operation, then it proceeds without requiring a global
   CLI `--confirm` flag.
3. Given a destructive action is triggered in TUI or Qt UI, when the action is
   high-impact, then the existing UI-level confirmation pattern is still
   enforced.
4. Given a non-UI CLI workflow, when write-capable commands run without
   interactive context, then existing confirmation semantics remain unchanged.

## Dependencies and decisions

- Aligns with requirement 027 interaction principles for explicit UI actions and
  contextual confirmation.

## Verification

- Add interface-specific tests for TUI and Qt UI write actions without
  `--confirm`.
- Add regression tests confirming non-UI CLI confirmation behaviour is
  unchanged.

## Change history

- 2026-11-26: created from 0.11 backlog planning to remove global `--confirm`
  friction in interactive TUI and Qt UI workflows.
- 2026-12-29: accepted in 0.11a19. `writesEnabled` allows a TUI or Qt
  standard save without a CLI confirm flag, and allows a CLI write only
  when that flag is set. `needsConfirmation` stays true for delete, remove
  and move on every surface. The board keeps `ConfirmMove` for a column
  move. The Qt template calls the same policy without importing PySide6
  at module import. No new ownership model, so no ADR.
