---
name: switch-worktree
description: Use when the user asks to see the existing worktrees of the current repository and move the session into one of them, from the main checkout or from another worktree (worktree 이동, 워크트리 전환, 다른 worktree로 옮겨줘, worktree 목록 보여줘, /switch-worktree [keyword]) in any repository and language. Not for creating a worktree.
---

# switch-worktree

**Speak to the user in their language.** The Korean wording below is for a Korean-speaking user.

Move the session into another existing worktree of the repository it runs in: list the worktrees, let the user pick one, and switch.

```
/switch-worktree             # list the worktrees and pick one by number
/switch-worktree <keyword>   # the worktree whose branch or path contains the keyword
```

## Steps

1. **Read the worktrees**: one row per worktree, the main checkout first, from the main checkout or any worktree. When it fails, the session is not in a git repository: say so and stop.
   ```bash
   cur=$(git rev-parse --show-toplevel) &&
   git worktree list --porcelain | sed -n 's/^worktree //p' |
   while IFS= read -r p; do
     [ "$(git -C "$p" rev-parse --is-inside-work-tree 2>/dev/null)" = true ] || { printf '%s\tno checkout\n' "$p"; continue; }
     b=$(git -C "$p" branch --show-current); [ -n "$b" ] || b="detached $(git -C "$p" rev-parse --short HEAD)"
     printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$p" "$b" "$(git -C "$p" log -1 --format='%cr · %s')" \
       "$(git -C "$p" --no-optional-locks status --porcelain | grep -c .)" \
       "$(git config --get "branch.$b.gh-merge-base" || printf %s -)" "$([ "$p" = "$cur" ] && echo current)"
   done
   ```
   Each row is path, branch, last commit, uncommitted changes, PR target (`branch.<branch>.gh-merge-base`, `-` when unset) and `current` on the worktree the session is in. A `no checkout` row (a bare repository, or a worktree whose folder is gone) cannot be entered.
2. **Narrow by the keyword**, when one was given: of the rows that can be entered, other than `current`, keep those whose branch or path contains it, case ignored. One row: go to step 4 without asking. No row: say so, and go on with every row.
3. **Show the list and ask**: number the rows that can be entered, other than `current`, and ask the user to answer with a number in the chat: a choice tool holds only a few options and cannot show the whole list.
   ```
   my-service 의 worktree
    #  브랜치                       마지막 커밋                    변경  PR 대상
    ·  develop (현재)               2시간 전 · Merge branch …      0     -
       ~/src/my-service
    1  feature/report-download      3일 전 · 다운로드 API 추가      2     develop
       ~/src/my-service-report-download
    ·  브랜치 없음(detached) 7개 — '전부'라고 하면 펼침
    ·  들어갈 수 없음: ~/src/my-service-old-task
   번호를 입력하세요.
   ```
   - Title the list with the main checkout's folder name, and write paths with `~` for `$HOME`. Write the commit time in the user's language and the commit subject as git prints it.
   - Fold the detached rows into one line, unless the user asked for all of them (`전부`) or the keyword matched them; shown later, they take the next numbers. List `no checkout` rows last.
   - When no row has a number, say there is no other worktree, and stop.
   - The answer is a number, or `전부`: show the folded rows and ask again.
4. **Move the session** to the chosen path, with a tool that moves the session into an existing worktree (Claude Code: `EnterWorktree` with `path: <absolute path>`):
   - When the session is in a worktree (the `current` row is not the first), first leave it, keeping it, with the tool that returns the session to where it started (Claude Code: `ExitWorktree` with `action: "keep"`; Claude Code refuses to move from one worktree straight into another outside `.claude/worktrees/`). When the session is then at the chosen path (the tool's reply names where it is), the move is done.
   - Otherwise call the move tool with the chosen path.

   When the session cannot be moved — the agent has no such tool (Codex and others), or the tool refuses — tell the user to open a new session with `cd "<path>" && <the agent's command>` (`claude`, `codex`, …) and where this session is now, and stop.
5. **Report** in one line the branch, path and uncommitted changes (from step 1) of the worktree the session is now in.

## Never

- Create, remove, prune, lock or unlock a worktree. Leave a worktree only with "keep": never remove it or discard its changes.
- Switch a branch, stash, or change a file in any worktree.
