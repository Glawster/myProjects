# 041: Legacy identifier migration

## Status

Completed

## Outcome

As a maintainer of persisted schemas and externally consumed identifiers, I need narrowly scoped naming exceptions and safe migrations without breaking existing data or integrations.

## Context

HWFC schema evolution showed that changing legacy names piecemeal to satisfy camelCase could break production; media consumers also rely on durable metadata identity.

## Scope

- Require a documented, narrowly scoped exception for legacy persisted identifiers, with affected interfaces and linked migration requirement.
- Prefer new canonical identifiers in new writes when a compatible migration exists; read legacy keys as fallback, prefer canonical keys when both exist.
- Plan migration atomically where possible, with backup, rollback, validation, compatibility and explicit removal criteria; never rename persisted fields merely to satisfy lint.
- Preserve project-specific schema, hosting and verification guidance during managed onboarding.

## Out of scope

- Blanket exemptions from project naming standards.
- Automatic production database modifications by OMPR.

## Acceptance criteria

1. Given a documented legacy schema, checks respect only the scoped exception and continue enforcing new project-defined names.
2. Given old and new keys, migration and compatibility tests show canonical precedence and no data loss.
3. Given a failed or interrupted migration, rollback or recovery is verified before deployment.
4. Given managed onboarding, project-owned exception and migration guidance remains intact.

## Dependencies and decisions

REQ-034 and existing naming standard; link project migration requirements and ADRs as applicable.

## Verification

Test documented exception boundaries, legacy/canonical inputs, interrupted migration and project-owned context preservation.

## Change history

- 2026-12-22: created from the 0.11 consumer-project consolidation review.
- 2026-12-28: accepted in 0.11a17. The managed guide requires one register entry
  per legacy identifier. `identifierPrefer` keeps canonical precedence, and an
  interrupted migration restores the backup. `ID-001` requires the register
  entry. Onboarding leaves an existing register unchanged. No framework ADR:
  projects link their own migration requirement or ADR from the register.
