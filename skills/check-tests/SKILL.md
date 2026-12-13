---
name: check-tests
description: "Review test quality or missing coverage, or fix and write tests on request. Questions such as 'are these tests enough?' or '테스트가 충분해?' are read-only reports. For production convention violations use check-conventions. For tests of an ongoing change use the applicable convention skill."
---

# Test check

Usage `/check-tests [all | --base REF] [report | select | strict]`

Use the [check-conventions engine](../check-conventions/SKILL.md) including its scope, permission table, impact gate, read-only safeguards, inventories, verification, retries and summary. Resolve mode before any action. `report` is the default for questions and reviews. A request to write tests authorizes only the requested test changes. `all` widens the inventory only.

Use [model selection by task](../coding-workflow/SKILL.md#model-selection-by-task). Listing test files is `fast`. Deriving missing boundary cases from a contract is `reasoning`. Writing an agreed test matrix is `balanced`.

## Test-specific phases

- **Scope and rules** — Load each stack's Test rules, their case-selection references and each conventions audit's “Tests — for `check-tests`” section. Compare every in-scope production file with the tests that exercise it, including existing tests outside the inventory as read-only context. Audit in-scope test files against the test rules. No duplication pass or documentation sync.
- **Missing-test records** — Collect `target file · rule ID · target behavior · input → expected result and side effects` for each case. Derive expectations from a contract, worked example or independent model. Verify each case in context. Drop cases already covered and report genuine uncertainty as `ask`.
- **Report** — Give locations, gaps, proposed cases, priorities, verification and coverage counts. In `report` stop here without writing tests, fixing lint, running commands that modify the tree, or creating build artifacts.
- **Edit** — In `select` or `strict` apply the engine's permission rules to existing tests and verified missing cases. One writer owns each build unit's tests and shared helpers. Never edit production, configuration, docs or unrelated tests. Never run a production-wide fixer. Report any need for changes outside test ownership.
- **Run** — Use the stack's build and test commands for affected units, covering written or edited tests and tests for the same classes. Report failures with output, including mismatches in production behavior. Never weaken expectations to pass.

Include proposed, written, fixed, failed and unrun tests separately in the engine summary. Verify that every production target was compared with its tests and that no file outside the authorized test scope changed.
