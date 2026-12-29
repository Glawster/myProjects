# 040: Verification and security standards

## Status

Completed

## Outcome

As a maintainer, I need release evidence to distinguish existing failures, regressions, automated acceptance and staging verification while guarding sensitive data.

## Context

HWFC delivery and consumer alignment reviews exposed baseline-failure and diagnostic-copy risks.

## Scope

- Record a baseline before changes; distinguish pre-existing failures from regressions without silently waiving release blockers.
- Map requirement acceptance to automated and real/staging verification, including skipped dependencies, schema migration and applicable language checks.
- Review superseded requirement scope and dependencies and record any outstanding acceptance explicitly.
- Require security/privacy checks for sensitive changes: no credentials or token-bearing messages in diagnostic copies, redacted logs, least privilege and safe fixtures.
- Use isolated fixtures and non-destructive previews for media/library and deployment tests; verify operational paths separately from mocked tests.

## Out of scope

- Publishing secrets, personal data or live diagnostics as test fixtures.
- Treating clean Git state as proof of validation.

## Acceptance criteria

1. Given a baseline failure, evidence identifies it separately from regressions and records a resolution or explicit approved exception.
2. Given a requirement with staging acceptance, completion evidence distinguishes automated and staging results and unmet checks.
3. Given credential-bearing input, diagnostic output excludes secrets and the security acceptance test verifies redaction.
4. Given a release candidate, applicable test/tool dependencies are installed and release gates report actual outcomes, including skipped tests.

## Dependencies and decisions

REQ-035, REQ-038 and existing testingProcess guidance.

## Verification

Review acceptance traceability and tests; use synthetic secret fixtures and representative clean-room/staging workflows without live secrets.

## Change history

- 2026-12-22: created from the 0.11 consumer-project consolidation review.
- 2026-12-29: accepted in 0.11a22. Release evidence has four parts: baseline
  failures, regressions, automated acceptance, and staging or clean-room
  results. A baseline failure stays visible until it is fixed or an explicit
  approved exception records why it remains. `diagnosticRedact` replaces
  token-like assignment values and `ghp_` / `github_pat_` tokens before a
  diagnostic copy is written. Application logging is unchanged. The
  acceptance test uses a synthetic secret in a temporary file. The
  release-candidate installed-dependency gate, including the seven-consumer
  wheel check, remains the next verification and is not claimed here. No new
  ownership model, so no ADR.
