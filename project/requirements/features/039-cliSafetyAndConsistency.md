# 039: CLI safety and consistency

## Status

Completed

## Outcome

As an operator, I need a consistent confirmation contract for mutation-capable CLI commands regardless of implementation language, so automation and interactive use are predictable.

## Context

HWFC maintenance commands and existing Linux and media scripts exposed flag and scheduler compatibility risks.

## Scope

- Use preview/no workflow side effects by default for mutating commands, with --confirm and -y as equivalent explicit opt-ins; distinguish read-only commands and preference persistence.
- Use discoverable subcommands and help, meaningful exit codes, path validation and failure messages across applicable languages.
- Reject obsolete mutation flags when migrating a CLI contract, with actionable migration guidance; preserve compatibility where explicitly approved and tested.
- Inventory scheduler and service commands affected by flags; document migration and verify their intended live/preview behaviour before cutover.
- Keep ambiguous media files and companion metadata safe; use temporary paths for verification.

## Out of scope

- Automatically editing consumers' crontabs, service units or real media stores.
- Changing unrelated command semantics.

## Acceptance criteria

1. Given a mutating command without confirmation, representative workflow files and external state remain unchanged.
2. Given either confirmation flag, the same explicitly intended changes occur.
3. Given a read-only command, no confirmation is needed; help and exit status match its behaviour.
4. Given obsolete arguments and scheduler examples, migration instructions and regression tests establish safe behaviour.

## Dependencies and decisions

REQ-035 and REQ-037; preserve approved project exceptions.

## Verification

Use parser, dry-run/no-write and confirmed-path tests plus scheduler migration review; exercise Bash and Python/PHP examples.

## Change history

- 2026-12-22: created from the 0.11 consumer-project consolidation review.
- 2026-12-29: accepted in 0.11a21. Mutating commands preview unless
  `--confirm` or `-y` is set. Either flag alone applies the change. `--yes` is
  rejected with a message that names the replacement. Read-only commands
  do not ask. Bash, Python and PHP fixtures show the preview and both
  confirm flags. No crontab or service unit was edited. No new ownership
  model, so no ADR.
