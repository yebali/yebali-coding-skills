---
name: check-conventions
description: "Audit code against installed conventions, including duplication and rule violations. Use report for reviews and questions (컨벤션 검토, 위반만 알려줘). Fix only when requested. For missing tests use check-tests, for structural complexity use check-structure, and for documentation drift use sync-docs."
---

# Convention check

Usage `/check-conventions [all | --base REF] [report | select | strict]`

Use each applicable [convention contract](../common-conventions/SKILL.md#the-contract-of-a-convention-skill) and its conventions audit. [check-tests](../check-tests/SKILL.md) reuses this process with test-only ownership. Report in the user's language.

## Permissions before tools

Resolve **scope** and **permission** independently. A review, question, ambiguous request or bare invocation defaults to `report`. An explicit read-only limit wins over any mode. An explicit request to fix without a mode uses `select`. Respect a narrower file or behavior limit throughout.

| Mode | Verified behavior-preserving fixes | Judgment items |
|---|---|---|
| `report` | Show proposed changes only | Show alternatives only |
| `select` | Apply within the requested scope | Present concrete options including leaving unchanged. Apply only the user's choices |
| `strict` | Apply within the requested scope | Apply only a verified rule-backed recommendation that preserves behavior. Leave undecided items unchanged |

**Impact overrides the table**, including script hits and extra passes. Classification as `fix` means the rule decides the form. It grants no authority to change behavior. Check callers, observable defaults, failure paths and persistence first.

- Formatting and imports may be mechanical. For inlining, extraction and other refactors verify ordering, evaluation count, visibility and side effects.
- Public APIs and defaults, authorization, transaction boundaries, listener delivery, database keys, constraints and data migrations require specific authorization. State the affected contract, callers, rollout risk and tests. Without authorization queue as `ask` without an automatic recommendation, even in `strict`. Do not ask again for a change already explicitly requested. Unresolved compatibility blocks application.
- In `report` do not edit, format, generate, stage, install, sync docs, write plans or create tests. Keep intermediate records in memory or outside the repository. Use read-only checks only. Inspect project commands for writes, including formatter flags, build outputs and Make targets. Skip unsafe or uncertain commands and name them. Never interpret missing checks as success. Compare before/after paths and contents including untracked work. Do not reset user changes.

## Execution

Follow [execution and verification](../coding-workflow/SKILL.md#execution-and-verification), including model selection by task. Collect exact lint hits with `fast`, use `reasoning` to decide the impact of changes and `balanced` to apply verified low-risk edits. Use file search and reading tools available in the session. Roles are responsibilities, and can run sequentially. Preserve explicit file lists, inventories and checks on every execution path.

## Phase 0 — Scope

1. Read the Contract of each installed language or framework skill. A matching framework and its dependencies form a stack. Do not audit a contained stack twice. Assign files by the stack's own listing command. Keep different stacks separate. Stop if none applies.
2. Use the [changed-file contract](../common-conventions/SKILL.md#changed-files) for committed, staged, unstaged and untracked files. Pass `--base REF` through to listing and lint when specified, otherwise use the recorded PR target or inference. `all` alone selects the whole tree. Intersect with any narrower user scope. Never expand an empty set. Report the base, empty sets, failures and ambiguity. Resolve ambiguous scope before applying edits.
3. Freeze the inventory of existing, eligible files. Count production, test and other inputs separately per stack. Inspect each file end to end. Never substitute a directory glob or pass an empty file list to a whole-tree default.
4. Up to five files in one build unit may run inline. Otherwise partition by stack and related directories, keeping production and tests together where practical (about 300 KB per partition). Assign shared files one owner.

## Phase 1 — Rules

Build a rule brief per stack. Load the Hard Rules tables of its Code rules, relevant conditional references, framework overrides, conventions audit checks, detail sections, judgment queue and extra passes. Read project instructions and the documents they route to. Project overrides take precedence. Respect approved declaration-local exceptions only within their stated scope. Do not invent exceptions or copy one into another file. Code rules can reach tests. Test design and missing coverage belong to `check-tests`.

## Phase 2 — Scan

Run each applicable report command on the eligible inputs. Interpret exits per Contract. Record actual script hits once. Check the documented blind spots and every remaining rule against its detail section. Honor checks assigned to the session and checks limited to `all`. Keep module-wide diagnostics outside the requested paths informational.

Return inspected paths, any inventories needed by extra passes, and records:
`file:line · rule ID or audit label · fix|ask · exact current text → replacement or deletion`.
Use `ask` for design choices, impact decisions or changes without an exact replacement. A verified insertion may cite an existing anchor. A clean partition still returns its inventory.

## Phase 2.5 — Verify

Re-read each candidate in context against the rule, callers and exceptions. Return `fix` with the final replacement, `ask` with reason and options, or `drop` with reason for false or stale hits. Recheck the impact gate. Track counts per partition. Re-scan failures, missing files and high drop rates as specified in coding-workflow. Recurring failure leaves the audit incomplete. Do not apply a partial audit.

## Phase 3 — Extra passes

Perform every applicable extra pass in each conventions audit, including cross-partition consolidation. Respect exclusions and placement rules. Verify candidates against their specific criteria. Use the same permissions as Phase 4. Report when a stack has no extra pass.

## Phase 4 — Report and authorized changes

Compare the **sets** of assigned and inspected paths. Report gaps, attempted retries, unverified checks and out-of-scope items. Group verified findings by check with location, rule, impact and proposal. Include judgment and extra-pass candidates separately.

**In report mode stop after the summary.** In edit modes re-read each target, apply only authorized verified records whose current text still matches, and report mismatches as unapplied. Use a fixer only when it can be restricted to the approved paths and edits, including when the branch changes during the run. Otherwise apply verified edits individually. Re-run the lint reports and focused build and test commands for the edited units. Do not weaken assertions to pass. Apply selected judgment items under the same checks and verify affected units again.

## Phase 5 — Documentation after edits

For authorized changes to a documented name, path, public contract, configuration, error code or default, run [sync-docs](../sync-docs/SKILL.md) in scoped mode if documentation edits are allowed. Otherwise report drift. Skip sync for private or formatting changes. Keep declaration-local exceptions in place. Never write new project rules or change installed skills as an audit side effect.

## Summary

Report scope and base, permission mode, stacks, inspected/eligible files by category, skipped files and commands, verification type (independent or self-review), retries, fix/ask/drop counts, proposals versus actual edits, extra passes, lint exits, focused test results, documentation status and any residual risks. In report mode state whether the tree stayed unchanged. A missing result is not a clean result.
