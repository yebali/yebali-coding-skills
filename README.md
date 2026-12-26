# yebali-coding-skills

Coding conventions as agent skills, in three layers: rules common to every language, rules of a language, and rules of a framework built on that language. Every rule carries an identifier (`PER-19`, `KTS-4`, `GO-4`, …) so a review, a commit message or a project document can cite it.

This file describes the skills: what each one is, how they depend on each other, and how to install and run them. How the repository is laid out and how to change a skill is in [AGENTS.md](AGENTS.md).

## Skill structure

There are three kinds of skill. Every installed skill is also a slash command under its own name.

| Kind | Skills | Named |
|---|---|---|
| Convention skills — hold the rules, applied while code is written | `common-conventions`, `kotlin-conventions`, `spring-conventions`, `go-conventions`, `coding-workflow` | for what they cover |
| Audit commands — check a codebase against the convention skills, on request | `check-conventions`, `check-tests`, `check-structure`, `sync-docs` | verb first |
| Branch commands — start and maintain the branch a change is made on | `start-dev-issue`, `start-qa-issue`, `start-hotfix-issue`, `switch-worktree`, `rebase`, `recommit` | verb first |

```
spring-conventions ──► kotlin-conventions ──► common-conventions ◄── go-conventions
                                                      ▲
      coding-workflow · check-conventions · check-tests · check-structure · sync-docs
      (reach a language or framework skill only through its Contract table)

start-qa-issue · start-hotfix-issue ──► start-dev-issue ──► switch-worktree        recommit ──► rebase
```

### Convention skills

Convention skills hold rules and are named for what they cover. They apply while code is written.

| Skill | Layer | Use it to |
|---|---|---|
| `common-conventions` | common | Write project docs an AI agent can search and trust (`DOC`), choose the cases a test needs (`TD`) and design HTTP APIs for the people who call them (`API`). Holds `scripts/changed-files.sh`, which lists a branch's changed files. |
| `kotlin-conventions` | language | Write, review, refactor or test Kotlin code: syntax and naming, comments, the shape of functions and classes, time, logging, failure handling, coroutines, and JUnit tests. Holds `scripts/kotlin-lint.sh`. |
| `spring-conventions` | framework, on `kotlin-conventions` | Write, review, refactor or test Kotlin Spring Boot code: controllers, clients, services, transactions, JPA/QueryDSL persistence, configuration, and the tests each kind of class needs. Holds `scripts/spring-lint.sh`. |
| `go-conventions` | language | Write, review or test Go code. Its rules build on the community-standard `cxuu/golang-skills`. Holds `scripts/go-lint.sh`. |
| `coding-workflow` | common | Set the baseline for any coding task: apply the convention skills that cover the code while writing, write the tests the change needs, run the lint and tests before saying done, plan and review parallel subagent work. |

### Audit commands

They hold no rule and name no language: each reads the Contract of the convention skills that apply to the repository.

| Command | It does |
|---|---|
| `/check-conventions [all\|--base REF] [report\|select\|strict]` | Audit the applicable code rules and duplication. Edit only on request. |
| `/check-tests [all\|--base REF] [report\|select\|strict]` | Review test quality and missing cases. On request, fix or write only tests. |
| `/check-structure [module]` | Finds code that follows every rule yet is too complex or tangled, and writes a refactoring plan. It never edits code. |
| `/sync-docs [restructure \| write <topic>]` | Finds where the markdown docs no longer match the code and fixes the docs by the `DOC` rules. It never edits code. |

For the two code and test audits, `all` widens the inventory only. By default use branch changes, including uncommitted and untracked files. [Scope selection](skills/common-conventions/SKILL.md#changed-files) explains `--base` and NUL-delimited paths.

- `report` is read-only and the default for questions, reviews and bare commands.
- `select` applies verified safe fixes and asks about judgment items. This is the default for a request to fix.
- `strict` also applies verified, behavior-preserving recommendations. Neither edit mode authorizes unrequested changes to behavior, contracts or stored data.

[Model selection](skills/coding-workflow/SKILL.md#model-selection-by-task) follows the task in both Claude Code and Codex. Choose a strong reasoning model for uncertain behavior or sensitive contracts, a balanced coding model for verified edits at scale, and a fast model for mechanical read-only inventory. A single risky line takes priority over batch size. A fixed session uses the same checks sequentially.

### Branch commands

They have no link to the convention skills.

| Command | It does |
|---|---|
| `/start-dev-issue <issue \| task>` | Creates a worktree and branch of the current repository from `origin/develop` for a PLTF Jira issue or a task described in words, and drafts the implementation plan as an HTML page. |
| `/start-qa-issue <issue \| task>` | Starts an issue or a defect found during QA on a `bugfix/` branch from `origin/release`, with the same HTML plan page. |
| `/start-hotfix-issue <issue \| task>` | Picks or creates the `hotfix/v<version>` branch and starts the fix on a `bugfix/` branch from it, with the same HTML plan page. |
| `/switch-worktree [<keyword>]` | Lists the worktrees of the current repository and moves the session into the one picked, from the main checkout or from another worktree. It never creates or removes a worktree. Works in any repository. |
| `/rebase [<branch>]` | Fetches and rebases with `--autostash`, and resolves the conflicts itself; the user is asked only where the two sides' changes cannot both hold. It then renumbers duplicate migrations, compiles, and runs the tests of what it resolved. Works in any repository. |
| `/recommit [<count>]` | Regroups the branch's own commits and uncommitted changes into logical commits, 3 or 4 unless a count is given. It asks before rewriting, keeps a backup ref, and never pushes. Works in any repository. |

The plan steps and the `plan.html` template live once, in `start-dev-issue`; the other `start-*` commands follow them with their own base and PR target. The `start-*` commands are written for the PLTF Jira project and work on the git repository the session runs in, which needs `develop`, `release` and `main` branches. Text given with an issue is taken as instructions for the work; text with no issue starts the work without one (start-dev-issue step 1). The plan page of `/start-dev-issue` takes its comment widget from the `draft-designs` skill of `yebali-work-skills` when that skill is installed beside it, and is written without the widget otherwise.

## Install

The skills install with the [`skills`](https://skills.sh/) CLI through `npx`; nothing else is needed.

```bash
npx skills add yebali/yebali-coding-skills -g -y            # the latest version, every skill, for the user
npx skills add 'yebali/yebali-coding-skills#v1.3.3' -g -y   # one version, by its tag
npx skills add yebali/yebali-coding-skills -l               # list the skills without installing
```

- `-g` installs for the user (`~/.agents/skills/`), so every project sees the skills. Without it they land in the current project (`.agents/skills/`).
- Agents that read `~/.agents/skills/` (Codex, Cursor and others) use them as installed; Claude Code gets a link under `~/.claude/skills/`. `-a <agent>` picks the agents.
- Install the skills together: they link to each other as siblings. `--skill <name> …` installs a subset; a convention skill needs the skills its Contract builds on.
- Update with `npx skills update -g`, or run the install command again. A pinned install is moved by installing another tag.
- A skill this repository has removed or renamed stays installed until it is removed: `npx skills remove <name> -g -y`.

Versions are git tags `v<major>.<minor>.<patch>` on `main` ([releases](https://github.com/yebali/yebali-coding-skills/tags)). The major number rises when a skill is renamed or removed, the minor when a skill is added or a rule ID is added, renamed or removed, the patch for every other change.

For Go code, also install the community-standard skills `go-conventions` builds on — every `cxuu/golang-skills` skill except `go-functional-options`, which `GO-6` replaces. `go-conventions` prints this command when they are missing and never installs them itself.

```bash
npx skills add cxuu/golang-skills -g -y --skill go-code-review go-concurrency go-context go-control-flow go-data-structures go-declarations go-defensive go-documentation go-error-handling go-functions go-generics go-interfaces go-linting go-logging go-naming go-packages go-performance go-style-core go-testing
```

## Rules

Rules live in the `references/` of each convention skill. A prefix names one file, and the file's name says what its rules cover. Each Hard Rules table is in numeric order within a prefix. Retired numbers stay unused. Compact tables include a reason or source in each row. For detailed explanations see the [common](skills/common-conventions/references/rationale.md), [Kotlin](skills/kotlin-conventions/references/rationale.md) and [Spring](skills/spring-conventions/references/rationale.md) rationale sections.

| Prefix | Skill | File | Area |
|---|---|---|---|
| `DOC` | `common-conventions` | `docs.md` | Structure of project docs |
| `TD` | `common-conventions` | `test-design.md` | Choosing test cases |
| `API` | `common-conventions` | `api-design.md` | Who may call an HTTP API, how many endpoints, paths and shapes, status codes, change |
| `KTS` | `kotlin-conventions` | `style.md` | Syntax, imports, files, comments and KDoc, DTO names |
| `KTD` | `kotlin-conventions` | `design.md` | Intermediates, parameters, method shape, standard library, abstractions |
| `KTR` | `kotlin-conventions` | `runtime.md` | Time, logging, failure handling, coroutines, files |
| `KTT` | `kotlin-conventions` | `testing.md` | Test structure, assertions, mocks, parameterization |
| `ARC` | `spring-conventions` | `architecture.md` | Layout, dependency injection, plain option, threads and lifecycle |
| `CTL` | `spring-conventions` | `controller.md` | Controllers, wire DTOs, status codes and PUT forms, inbound adapters |
| `CLI` | `spring-conventions` | `client.md` | Outbound HTTP clients |
| `SVC` | `spring-conventions` | `service.md` | Services, Command/Result, exceptions and error codes, cross-domain communication, events |
| `TX` | `spring-conventions` | `transactions.md` | Transaction boundaries, external calls, locks |
| `PER` | `spring-conventions` | `persistence.md` | Repositories, queries, entities, migrations |
| `CFG` | `spring-conventions` | `configuration.md` | Environment placeholders and `@ConfigurationProperties` classes |
| `TST` | `spring-conventions` | `testing.md` | How a Spring-backed test is written |
| `COV` | `spring-conventions` | `test-coverage.md` | Which tests a suite needs |
| `GO` | `go-conventions` | `design.md` | Packages, dependencies, the HTTP boundary, interfaces, context, constructors, comments |
| `GOT` | `go-conventions` | `testing.md` | Assertions, case tables, fuzz tests, parallelism, time, test flags |

`rationale.md` says why a rule exists. `examples/` holds one worked example file per rule file. `conventions-audit.md` and `structure-audit.md` hold what the commands need beyond the rule text. A `⚠` marks a rule whose violation corrupts data, breaks the wire contract or misleads every reader.

A rule states one behavior for each condition it names: "when A, do X; when B, do Y". A framework skill states how a language rule applies under that framework (`spring-conventions` `architecture.md` §7).

A case a rule does not fit is not recorded as an exception in the project. Either the code changes, or the rule gains the condition here, stated so that a reader who does not know the project can test it. A value or a name a rule leaves to the project (a page cap, a tier table) is the project's setting, not an exception. A project's own instructions (`CLAUDE.md`, `AGENTS.md`, `docs/`) override these rules. List only the differences there, keyed by rule ID, and cite the skill for the rest. A rule of the project's own takes the project's own prefix, never one of the prefixes above.

## Verification

Run `bash scripts/check.sh` from a checkout with Git tags, Bash, Git and Python 3. The [release checks](AGENTS.md#release-checks) cover cross-runtime comparisons, review and edit permissions, repeat runs, transaction events and key upgrades. CLI comparisons are opt-in.

## Lint

```bash
bash skills/kotlin-conventions/scripts/kotlin-lint.sh [a.kt b.kt]                         # Kotlin rules; no arguments = whole repository
bash skills/kotlin-conventions/scripts/blank-line-before-return.sh [--fix] [a.kt b.kt]    # KTS-7
bash skills/spring-conventions/scripts/spring-lint.sh [a.kt b.kt]                         # Spring rules
bash skills/go-conventions/scripts/go-lint.sh [--all | --base REF] [--fix | --list [-z]]
bash skills/common-conventions/scripts/changed-files.sh [--all | --base REF] [-z] '<path pattern>'
```

Run them from anywhere inside the project's repository. The Kotlin and Spring lints print one `path:line: [ID] message` line per hit, exit 1 when anything is found and 2 when no source file was scanned; `BASE_PACKAGE=com.acme` sets the root package for the fully-qualified-name check. `go-lint.sh` lints a module that has no `golangci-lint` configuration with `skills/go-conventions/assets/golangci.yml`, and runs `govulncheck` when it is installed. A lint covers only the mechanically checkable subset of the rules.
