# Requirement 042 implementation prompt

Implement requirement 042 ([UI write mode enabled by default](../features/042-uiWriteEnabledByDefault.md)).

## Goal

Make write operations default-on in interactive TUI and Qt UI flows, without
requiring a global CLI `--confirm` flag, while preserving existing destructive
UI confirmation patterns and non-UI CLI behaviour.

## Mandatory outcomes

- Detect interactive TUI context and allow standard write operations without
  requiring global `--confirm`.
- Detect interactive Qt UI context and allow standard write operations without
  requiring global `--confirm`.
- Preserve explicit destructive-action confirmation inside UI flows.
- Keep non-UI CLI confirmation semantics unchanged.

## Constraints

- Do not weaken destructive safety protections in UI contexts.
- Keep behaviour deterministic and testable across interface modes.

## Deliverables

- Implementation updates for interface-aware confirmation defaults.
- Tests for TUI and Qt write-default behaviour.
- Regression tests for unchanged non-UI CLI confirmation rules.
