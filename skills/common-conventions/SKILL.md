---
name: common-conventions
description: Use when writing or editing a project's markdown docs (README, AGENTS.md, CLAUDE.md, docs/) when designing, changing, merging or opening an HTTP API (which endpoints exist, paths, status codes, error and list shapes, long-running jobs, compatibility, public API), or when choosing the cases a test needs, in a project of any language. Holds the language-independent rules the language and framework convention skills build on — DOC rules for docs an AI agent can search and trust, TD rules for test-case design, API rules for HTTP APIs — and the script that lists a repository's changed files.
---

# common-conventions

The conventions that do not depend on a language or a framework. `kotlin-conventions`, `go-conventions` and the skills built on them cite these rules instead of restating them, and the shared commands (`check-conventions`, `check-tests`, `check-structure`, `sync-docs`) read them. `<common-conventions>` below means this skill's directory.

## Before writing

| You are | Read |
|---|---|
| writing or editing a markdown doc of the project | [docs.md](references/docs.md) — `DOC` |
| choosing which cases a test covers | [test-design.md](references/test-design.md) — `TD` |
| adding, changing, merging or removing an HTTP endpoint, or opening an API to callers outside the team | [api-design.md](references/api-design.md) — `API` |
| a rule seems wrong for the case at hand | [rationale.md](references/rationale.md) |

How a test is written in a given language (names, assertions, fixtures) is that language's convention skill, and so is how an endpoint is written in a given framework (annotations, handlers, request and response types).

## Rule IDs

| Prefix | Document | Area |
|---|---|---|
| `DOC` | `references/docs.md` | Structure of project docs |
| `TD` | `references/test-design.md` | Choosing test cases |
| `API` | `references/api-design.md` | Designing an HTTP API for its callers |

A prefix names one document. A project names its own rules with its own prefix.

## Precedence

1. The project's own instructions (`CLAUDE.md`, `AGENTS.md`, `docs/`) override this skill.
2. A language or framework convention skill states how a rule here applies in that language; where it says nothing, the rule applies as written.

## Changed files

```bash
bash <common-conventions>/scripts/changed-files.sh '\.kt$'          # files changed on this branch whose path matches
bash <common-conventions>/scripts/changed-files.sh --all '\.go$'    # every matching file of the repository
```

Run in the target repository. Use `--base REF` for an explicit comparison, including a known PR target. Otherwise the script reads `branch.<current>.gh-merge-base` saved by the issue starters, preferring its remote copy. It falls back to the nearest merge base among local and origin develop, main, master, release and hotfix branches. It reports `base: <ref>` and warns on ties with distinct merge bases. If none exists, `base: none` includes only working changes and untracked files. `--all` skips comparison and excludes `--base`.

Output paths are relative to the repository root. Use `-z` and NUL-aware consumers for machine input. Never split file lists on whitespace. Line output rejects embedded newlines. Exit 0 includes no matches. Exit 2 means invalid arguments, Git failure or an unusable scope. Stop on errors. Preserve the chosen base across listing and lint. Use the same eligible paths for verification and edits, excluding generated and build files.

## The Contract of a convention skill

A convention skill for a language or a framework carries a `## Contract` section in its `SKILL.md`: one table with the fields below. The shared commands read that table and nothing else about the skill, so a new language or framework is one new skill and no edit elsewhere.

| Field | Holds |
|---|---|
| Applies when | The condition on the repository under which the skill's rules apply |
| Builds on | The convention skills whose rules also apply to the same files |
| In-scope files | The command that lists the files the rules cover: those changed on the branch, and with its all flag every one |
| Code rules | The reference files whose Hard Rules tables hold the rules for production code |
| Test rules | The reference files for test code and for which tests must exist |
| Conventions audit | The file with what `check-conventions` needs beyond the rules: checks, judgment notes, extra passes |
| Structure audit | The file with what `check-structure` needs, or `—` |
| Lint | The commands that report and that fix, and what their exit codes mean |
| Build and test | The commands that prove an edit compiles and its tests pass |
| Docs profile | Where `sync-docs` finds the modules, versions, configuration keys and commands |
