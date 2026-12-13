---
name: coding-workflow
description: "Use when starting ANY coding task — implementing, refactoring, fixing bugs, writing or running tests, or exploring code — in a repository of any language, before the first code read or edit, and before dispatching ANY subagent. Sets the always-on baseline: apply the convention skills that cover the code (the *-conventions skills installed beside this one) while writing, write the tests the change needs, run the lint and tests before saying done, and coordinate and verify work across execution environments."
---

# Coding Workflow — Always-On Baseline

Loaded at the start of every coding task. It owns the cross-cutting execution policy; keep each policy to one short H2 section. The rules themselves live in the convention skills — one per language and one per framework, each named `*-conventions` and installed beside this skill.

## Write it right the first time

The `check-conventions` and `check-tests` skills catch what slipped through; they should find little. Apply the rules while writing, not afterwards.

1. **Find the convention skills that cover the task.** Read the `## Contract` of each `*-conventions` skill installed beside this one ([the Contract](../common-conventions/SKILL.md#the-contract-of-a-convention-skill)). A skill covers the task when its *Applies when* condition holds in the repository and the files you touch match its *In-scope files*; the skills it *builds on* cover the same files. A repository holding several languages follows each skill on its own files.
2. **Before writing**, follow each covering skill's "Before writing code": the Hard Rules table of every reference the change touches.
3. **Tests for the change** are part of the change, not a follow-up: follow each covering skill's "Tests for the change". A change that adds or alters behavior is not done until its tests are written and run.
4. **Before you say done**, check each covering skill's "Rules most often broken" where it has one, then run its "Before you say done" step: the *Lint* report command clean on the touched files and the *Build and test* commands green.

- A lint exit code its Contract describes as "nothing scanned" or "tool missing" is never read as clean: fix the file list or report the tool.
- Code no convention skill covers follows the project's own instructions and its own lint and tests; the sections below still apply.

## Execution and verification

### Model selection by task

Respect an explicit user choice. For each unit of work, use the first matching row. Reassess when the work changes. Risk takes priority over file count, including during read-only review.

| Priority | When to use it | Capability to select | Acceptance check |
|---|---|---|---|
| 1 · `reasoning` | A decision needs evidence across callers, conflicting rules, uncertain behavior or a sensitive contract such as authorization, API defaults, transactions, event delivery or stored data | A model strong in multi-step reasoning, tracing dependencies and testing counterexamples | Trace the affected paths, name the invariant and verify at least one failure or boundary case. Keep unresolved decisions open |
| 2 · `balanced` | The contract and expected outcome are settled. Implement a bounded change, write tests from agreed cases or apply the same verified edit across many files | A coding model that balances accuracy and throughput, maintains consistent edits across files and can use the required tools | Compare the exact diff with the approved scope, run focused checks and verify that repeating a mechanical edit makes no further change |
| 3 · `fast` | Read-only enumeration, exact matching or grouping tool output with a deterministic answer and no semantic judgment | A low-latency model accurate at structured extraction. Prefer a script alone when it fully answers the question | Reconcile the returned paths or records with the source inventory |

Separate mixed work when possible. Listing 200 files is `fast`, applying a verified import change to them is `balanced`, and deciding whether a single listener may run after rollback is `reasoning`. If a batch exposes an uncertain case, isolate it for reasoning. A missing path alone calls for a targeted rescan.

The session assigning work selects the model before dispatch. Include the assigned role, scope and acceptance check in the task. A worker already assigned a role executes that check directly. A local listing, build or test command does not require model selection.

When selection is available and authorized, use the environment's explicit role mapping or match available model descriptions to the required capabilities. Check tool access and context capacity first. Among equally suitable options prefer lower cost, then lower latency when known. When launching an agent CLI, pass the chosen model explicitly. Never rely on an implicit CLI default, guess an identifier or switch solely because a retry occurred. Record the role, deciding evidence and requested model for delegated or CLI runs. Distinguish a confirmed selection from an unconfirmed request.

In a fixed session, perform the same passes sequentially with their acceptance checks. If no suitable model can be selected, keep supported work in-session and report any verification that remains unavailable. Selection never grants permission to delegate, edit or change behavior.

### Scope and permissions

Use available file, search, shell and question tools. If a question tool is unavailable, ask in the conversation.

A request to explore, compare or audit is read-only unless edits are requested. Apply coding and test completion requirements only to authorized changes. For reports use the [audit permission rules](../check-conventions/SKILL.md#permissions-before-tools).

- Start with the actual file inventory. Define the allowed files, target behavior, signatures, dependencies, relevant rule IDs and acceptance checks for each unit. Give shared files (migration numbers, manifests, permission tables and test helpers) one owner.
- Run independent units in parallel only when available and permitted. Respect the runtime's limits. Otherwise perform the same steps sequentially. A role is a pass, not a required tool or agent. Split by domain, keeping implementation layers together and test writers grouped by build unit.
- Give delegated work the exact file list and instructions. Read-only roles never edit. Writers do not commit or run competing builds. The session reviews diffs and runs focused verification once per affected unit.

### Scan → verify → fix

1. **Scan** read-only. Return inspected paths and candidate records with exact code and rule evidence.
2. **Verify** read-only. Re-read the source and evaluate each candidate against callers, tests and project overrides. Prefer an independent verifier when available and authorized. Label a separate pass by the same session as self-review.
3. **Fix** only when authorized. Apply verified edits after confirming the target still matches. A mismatch is reported unapplied. A report stops before this step.

Retry failed or malformed reports once with the specific gap. Re-scan only missing files for an incomplete inventory, or the affected partition when verification drops more than 30% of its records. Verify the new results. Complete unresolved work inline if possible and identify any remaining coverage gaps. Never treat an uninspected file as clean.

### Review against the plan

Compare each diff with the starting tree, including untracked files. Preserve pre-existing work. Check ownership, signatures, cross-unit behavior and the applicable rule IDs. Correct mismatches within scope and rerun affected checks. Report missing evidence, failures and the verification method.
