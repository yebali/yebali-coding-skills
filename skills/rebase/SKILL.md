---
name: rebase
description: Use when the user asks to rebase the current branch onto its base branch or to resolve the conflicts of a rebase (리베이스, rebase, 리베이스 충돌 해결, base 브랜치 최신으로 따라잡기, /rebase [branch]) in any repository and language.
---

# rebase

**Speak to the user in their language.** The Korean option labels below are the wording for a Korean-speaking user.

Rebase the current branch onto the latest commit of its base branch, and resolve what stands in the way yourself: conflicts, duplicate migration versions, and the compile errors the two sides cause together. The user decides only where both sides' changes cannot hold (step 5). The reference is `origin/<base>`, or the local `<base>` when that branch does not exist on the remote. Works in any repository; the language only decides the compile command of step 8. Runs no linter or formatter, and never adds a commit.

```
/rebase [<branch>]
```

## Target branch

The argument — the branch to rebase onto (`develop` / `release` / `main`, etc.). **Use it only when the user gave one.** When empty, the target is the branch recorded for or found from the current branch (step 2) — never switch it to `develop` or another branch on your own.

## Steps

1. **Check for an operation in progress**: run `git status`. A rebase stopped on a conflict (unmerged paths): do not start another one. Finish it from step 5 and keep what is already resolved; its base ref and old tip are the commits in `rebase-merge/onto` and `rebase-merge/orig-head` (`git rev-parse --git-path <name>` prints the path). Any other operation in progress — a rebase stopped for editing, a merge, a cherry-pick: stop immediately and report to the user.
2. **Resolve the target branch**: use the argument when given. Otherwise use `git config --get branch.<current branch>.gh-merge-base` when it is set (the start-dev-issue, start-qa-issue and start-hotfix-issue skills record the PR target there, and it outlives the reflog). Otherwise read the first line of the branch reflog, `git reflog show --format=%gs <current branch> | tail -1` → `branch: Created from <base>`, and strip a leading `origin/`. When the current branch is itself a shared branch (`main`, `master`, `develop`, `release`), the target is its own `origin/<current branch>`. When the base is unknown (`HEAD`/commit id, no reflog), do not guess — ask the user and stop.
3. **fetch**: `git fetch origin` — fetches **all branches** of the remote (refreshes every `origin/*` tracking ref, not one branch). If the fetch fails, report the error and stop. After a successful fetch, use `origin/<branch>` as the base ref when it exists, otherwise the local `<branch>`. When neither exists, report and stop.
4. **rebase**: note the old tip (`git rev-parse HEAD`), then run `git rebase --autostash <base ref>`. When it succeeds and HEAD is still the old tip, nothing came in: go to step 9. `--autostash` stashes tracked changes before the rebase and re-applies them after it — do not run `git stash push` / `git stash pop` by hand (the stash stack is shared across worktrees).
5. **On a rebase conflict — resolve it yourself.** Git stops at one commit of the branch at a time. At each stop:
   - **Learn what both sides wanted.** The commit being applied: `git show REBASE_HEAD`. The base's changes to the conflicted files (`git diff --name-only --diff-filter=U`): `git log -p <old tip>..<base ref> -- <file>`, once per file, since it is the same at every stop. A message often says how the two fit together. In a rebase `HEAD`/`ours` is the base with the commits applied so far, and `theirs` is the branch's own commit.
   - **Write the code in which both changes hold**, then read the whole function or section: lines outside the markers were merged unseen.

     | Conflict | Resolution |
     |---|---|
     | Both sides changed the same lines | The base's current code with the commit's change made to it, never one side taken whole |
     | Both sides added something at the same place (a test, an import, a list entry) | Both, the base's first, each one complete: git leaves a closing line the two share (a `}`) only once, after the markers, so the first one needs its own |
     | `deleted by us` — the base moved, renamed or split the code the commit changes | Make the commit's change where the code lives now, then `git rm` the old file |
     | The base already has the commit's change | The base's version. Git drops the commit when nothing is left of it |
     | A generated file or a lock file | Resolve its source, then run the tool that writes it. A count or a hash can be wrong without any marker |

   - **Go on**: check that no conflict markers are left (`grep -nE '^(<<<<<<<|>>>>>>>)( |$)' <files>`), `git add` the resolved files by name (the user's untracked files lie in the same tree), and run `GIT_EDITOR=true git rebase --continue`. A new conflict goes back to the start of this step.
   - **Ask only where both changes cannot hold**: each side gave the same behavior a different result (a limit, a default, a permission, a text), or the base removed what the commit extends, and neither the messages, the tests nor the docs say which one stands. A binary file that both sides changed counts too; the size or the difficulty of a conflict does not. Resolve the rest of the stop first, then ask with choices that name each effect in one line: **base 쪽으로** · **내 브랜치 쪽으로** · **rebase 취소** (`git rebase --abort`, report, and stop).
   - **After the last commit**, when you resolved a conflict, compare each commit with its rebased version: `git range-diff --creation-factor=100 <base ref> <old tip> HEAD`. When a change of the branch is gone and the base does not have it either, put it back in the working tree.
   - With `--autostash`, git re-applies the stashed changes by itself once the rebase finishes — after `--continue` completes, or after `--abort`.
6. **Rebase succeeded but the autostash re-apply conflicted**: `git status` lists unmerged paths with no rebase in progress, and git **keeps the stash entry** (message `autostash`). Resolve the files as in step 5; here `Updated upstream` is the rebased branch and `Stashed changes` the user's uncommitted work. Then run `git restore --staged <those files>`, so that work is uncommitted again. Leave the stash entry: it is the only copy of the work as it was. The final report names it (`git stash list --format='%gd %gs'`) with the command that drops it, `git stash drop stash@{<n>}`. Never use a bare `git stash pop`/`drop`: other worktrees or sessions may have pushed entries to the same stack.
7. **Migration version collision check**: when the rebase brings in new migrations from the target branch, their **version numbers often collide** with the current branch's migrations — Flyway rejects two files with the same version, yet the rebase and the compile both pass. Skip this step when the repository has no Flyway-style files (`V<version>__<desc>.sql`); for another numbered migration tool (golang-migrate `000001_name.up.sql`, etc.) apply the same idea to its numbering. Find duplicate versions per directory (different directories may share a version; git-ignored build output is left out):
   ```bash
   git ls-files -co --exclude-standard | grep -E '(^|/)V[0-9][0-9._]*__[^/]*\.sql$' \
     | sed -E 's#^(.*/)?(V[0-9][0-9._]*)__[^/]*$#\1 \2#' | sort | uniq -d   # prints "<dir>/ V43"
   ```
   **If there are duplicates**: rename the current branch's migrations in that directory (the files `<base ref>` does not have) to the versions after the base's highest, in their order, so that one building on another still runs after it. Move the highest number first, so that no new name is still taken, and keep the SQL content (`git mv V43__x.sql V44__x.sql`). Do not commit the rename; say that it needs a new commit when the file was already committed. Then go on to **step 7-1**. A duplicate between two files of the base is not the branch's to fix: report it and rename nothing. **If there are none**, go straight to step 8.

7-1. **Update doc references to the renamed migration (only when a rename happened)**: changing only the version number in the file name breaks neither compilation nor tests, so any document that cites that number **silently points at a different migration**. For each renamed number, find the doc references and update them:
   ```bash
   # Find every doc that cites the old number (e.g. V95) of a renamed migration
   git grep -n --untracked "V95" -- '*.md'
   ```
   **Do not bulk-replace** — the same token may point at a *different* migration that the target branch brought in, so read each line's context and change only the lines that refer to my migration. Finish with a check that every migration file name cited in the docs exists:
   ```bash
   files=$(git ls-files -co --exclude-standard)
   git grep -hoE --untracked "V[0-9][0-9._]*__[a-zA-Z0-9_]+\.sql" -- '*.md' | sort -u | while read f; do
     echo "$files" | grep -qE "(^|/)$f$" || echo "❌ missing file: $f"
   done
   ```
   (Example placeholders such as `V43__x.sql`/`V44__x.sql` in this skill's own docs are a normal result of this check.) **Never commit** the doc changes — report the changed files and let the user stage them.
8. **Compile what changed**: find the build tool from the files at the repository root (and in the directories of the changed files, `git diff --name-only <base ref>...HEAD`) and compile main and test sources of what changed. Common commands:

   | Build file | Command |
   |---|---|
   | `settings.gradle(.kts)` / `build.gradle(.kts)` | `./gradlew :<module>:testClasses` per changed module (the `include(...)` lines of the settings file; commented-out ones do not count). When build logic (`buildSrc`, `gradle/`, the root build file) or a module others depend on changed, `./gradlew testClasses` |
   | `pom.xml` | `mvn -q test-compile` (`-pl <module> -am` for a changed module) |
   | `go.mod` | `go build ./... && go test -run '^$' ./...` in each changed Go module |
   | `Cargo.toml` | `cargo check --all-targets` |
   | `tsconfig.json` | `npx tsc --noEmit -p <tsconfig>` |

   When the repository documents its own build command (README, CONTRIBUTING, AGENTS.md), use that. When nothing compiles (Python, plain JavaScript, docs only, or a build tool not listed and not documented), skip this step and say so.

   **On failure**, find the change behind the error. When one side changed a name, a signature or a type that the other side's code uses, make that code follow the change, in the smallest edit, and compile again. When the fix would choose between two behaviors, ask as in step 5. When neither the failing file nor what it uses differs from the base (`git diff --name-only <base ref>`), the error is the base's own and not the branch's to fix: report the failed command and the key error message (top 20 lines) and stop.

   **When you resolved a conflict or fixed an error**, also run the tests that cover those files; the others are left to the PR CI. Change an expected value only when the other side's change explains the new one, and name it in the report. Leave these fixes uncommitted.
9. **Final report (in Korean)**: number of rebased commits, the new base (base ref and its short SHA), each conflict with its resolution in one line (and the user's answer where you asked), whether the autostash was re-applied cleanly (or its stash entry kept), the migration check result (none / duplicates / renamed, and the number of doc references updated), the compile and test results (commands run, or skipped and why), the changes left uncommitted, and the old tip, which still holds the branch as it was before the rebase.

## Notes

- A rebase rewrites history. When the current branch has already been pushed, say in the final report that a `git push --force-with-lease` is needed afterwards. Never force-push a shared branch (`main` / `master` / `develop` / `release`) in any form — use `--force-with-lease` only on your own work branch.
- When the current branch equals the target branch (e.g. `/rebase` on `develop`), the operation is close to a fast-forward against the remote and is allowed as is — it is harmless.
- **A migration version collision is the most common cause of post-rebase test failures.** When two branches add a migration with the same next number (`V43`, etc.), the rebase itself finishes cleanly (different files, so no conflict) but Flyway rejects the two files with the same version. The compile does not catch it (it surfaces only when the application or an integration test starts), so step 7 always checks up front instead of leaving it to be found in CI. When renaming, keep the SQL content and raise only the version number in the file name (also check that table/index names do not collide with the other migration). **A rename does not break the build, it only makes the docs stale** — the doc reference update of step 7-1 must go in the same change as the rename.
