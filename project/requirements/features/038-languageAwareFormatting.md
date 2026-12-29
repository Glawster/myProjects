# 038: Language-aware formatting

## Status

Completed

## Outcome

As a maintainer of mixed-language repositories, I need repeatable formatting and validation appropriate to the languages present, without imposing unrelated tools on other projects.

## Context

HWFC 0.6.1 and 0.7 demonstrated PHP and HTML formatter integration; the user chose four-space indentation for Python, PHP and HTML on 2026-12-11.

## Scope

- Retain Black and Ruff for Python; use four spaces per indentation level in Python, PHP and HTML, and no indentation tabs.
- Provide opt-in or managed PHP CS Fixer configuration using PSR-12, target-compatible migration rules, short arrays, ordered/unused imports, single quotes and multiline trailing commas; disable risky fixers and exclude generated/vendor directories.
- Provide js-beautify configuration for HTML and mixed PHP templates with four spaces, PHP templating, no automatic wrapping, at most one preserved blank line and a final newline. Verify the supported tool version rather than hardcoding a consumer version.
- Detect applicable languages and install staged-path pre-commit hooks in HTML-before-PHP order; preserve project-owned overrides and hooks, exclude caches and report missing tools without auto-installing.
- Provide report-only checks, PHP syntax checks and formatter convergence over tracked sources. Keep bulk formatting separate from functional commits; document project-owned blame-ignore revisions.

## Out of scope

- Bulk formatting of consumer repositories during an OMPR update.
- Introducing PHP/Node tools into Python-only or WoW repositories.

## Acceptance criteria

1. Given a supported language mix, create/migrate/update/check deploy consistent applicable settings without overwriting project-owned content or adding unrelated dependencies.
2. Given staged mixed PHP/HTML, both formatters run in order; a second pass changes nothing and syntax and semantic rendering tests pass.
3. Given missing tools, report-only checks fail clearly with actionable instructions and do not write source files.
4. Given source checkout and wheel installs, managed configurations and hooks agree and repeated updates are idempotent.

## Dependencies and decisions

REQ-031, REQ-019 and REQ-035; record ownership decisions if necessary.

## Verification

Run fixture-based role, preservation, convergence and missing-tool tests; run the real formatter pipeline on representative HWFC and NIWFF checkouts.

## Change history

- 2026-12-22: created from the 0.11 consumer-project consolidation review.
- 2026-12-29: accepted in 0.11a20. Create, migrate and update install PHP CS
  Fixer and js-beautify only when tracked PHP or HTML is present. A
  Python-only project and a WoW addon gain neither. Hook versions are read
  from the installed tools, HTML before PHP. Check reports a missing tool
  and does not install it or edit sources. The existing overwrite policy
  covers the two formatter configs, so no ADR.
