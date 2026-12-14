---
name: recommit
description: Use when the user asks to regroup the current branch's commits and uncommitted changes into a few logical commits (커밋 정리, 커밋 다시 나누기, 커밋 재구성, 커밋 논리적으로 나눠줘, recommit, /recommit [count]) in any repository and language.
---

# recommit

**Speak to the user in their language.** The Korean option labels below are the wording for a Korean-speaking user.

Replace the current branch's own commits and its uncommitted changes with a few commits, each holding one logical change. The files end up exactly as they were: only the commit boundaries and messages change. Works in any repository. Runs no build, test, linter or formatter, and never pushes.

```
/recommit [<count>]
```

## Commit count

The argument — how many commits to end with, a positive integer. When empty, aim for 3 or 4, whichever fits the logical units of the change. When the change does not hold that many units (the given count, or 3 when empty), propose the number it does hold and say why in step 4 — never split one logical change only to reach a number.

## Steps

1. **Check the state**: run `git status`. Stop and report when a rebase, merge, cherry-pick, revert or bisect is in progress, or when `HEAD` is detached.
2. **Resolve the start commit**: resolve the base branch as [rebase](../rebase/SKILL.md) step 2 does, without fetching. The base ref is `origin/<base>` when it exists, otherwise the local `<base>`; the start is `git merge-base HEAD <base ref>`. On a shared branch (`main`, `master`, `develop`, `release`) the base ref is its own `origin/<current branch>`, so only commits that were never pushed are rewritten. When the base is unknown, or a shared branch has no remote counterpart, ask the user and stop.
3. **Read the change**, read-only: `git log --format='%h %ae %s' <start>..HEAD`, `git diff <start>` (commits and tracked changes together) and `git status --porcelain` (untracked files; ignored files stay out). When there are no commits after the start and no changes, say so and stop.
4. **Propose the commits and ask**: show each commit in order — its message and its paths — and wait for the answer before changing anything.
   - Group by purpose, not by the old commits or by file type: a behavior with its tests and docs; a mechanical change (rename, move, format) apart from a behavior change. Order the commits so that each one builds on the ones before it.
   - Every changed path goes into exactly one commit. Split a file across two commits only when it holds two logical changes, and name the split in the proposal.
   - Write the messages in the language and format the repository uses: its documented commit rule when there is one, otherwise the style of `git log -20 --format=%s <base ref>`. Keep issue keys the old messages carried.
   - List the untracked files separately. Leave out a file that looks like a secret or a local artifact (`.env`, credentials, editor or scratch files) and say so.
   - Say so when the old commits include a merge commit (it is flattened), a commit by another author (it is re-authored as the current user), or commits already pushed (step 8).
   - Ask with choices: **진행**, **개수 변경** (ask the number, propose again), **취소** (stop, nothing changed). When the user asks for another grouping or message, revise and ask again.
5. **Back up**: snapshot the old commits and every file into one commit that a ref keeps.
   ```bash
   orig=$(git rev-parse HEAD)
   git add -A
   snap=$(git commit-tree "$(git write-tree)" -p "$orig" -m "recommit backup")
   git update-ref "refs/backup/recommit/$(git branch --show-current)" "$snap"
   ```
6. **Rewrite**: `git reset -q <start>` moves the branch back and empties the index; the working tree is untouched. Then, per commit of the proposal, `git add -- <paths>` (a deleted path and both sides of a rename included) and `git commit -m <message>`.
   - For a split file, stage only its part: save `git diff -- <file>` outside the repository, keep the hunks of this commit, and `git apply --cached <patch>`. The rest is staged by `git add` in its own commit.
   - Never pass `--no-verify`. When a commit fails (a hook rejects it), report the output and ask: **복구** (step 7's restore) or **여기서 멈춤** (leave everything as it is).
7. **Verify**: `git diff --stat <snap> HEAD` must list only the files left out in step 4 — nothing at all when none were — and `git status --porcelain` only those same files. On any other difference, report it, restore, and stop:
   ```bash
   git reset -q --hard <snap> && git reset -q <orig>   # old commits back; the old uncommitted changes return unstaged
   ```
8. **Final report**: the old commits and the new ones (`git log --oneline <start>..HEAD`), the files left out, the backup ref with the restore command above and the command that removes it (`git update-ref -d <ref>`), and — when the old commits had been pushed — that a `git push --force-with-lease` is needed.

## Notes

- The rewrite changes history. Never push, and never rewrite a pushed commit of a shared branch: step 2 keeps those out of the range.
- The backup ref of a branch is overwritten by the next run on that branch. It holds the last state before a rewrite, not a history of them.
- What was staged before the run is not remembered: after a restore every old uncommitted change is unstaged.
- Only the final files are guaranteed equal to the old ones. A commit in the middle may not build; the proposal's order keeps that unlikely, and nothing checks it.
