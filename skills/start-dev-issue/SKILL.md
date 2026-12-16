---
name: start-dev-issue
description: Use when the user hands over a PLTF Jira issue URL, key, or number to start developing it, alone or with instructions for the work (이슈 작업 시작, 개발 이슈 시작, 이슈 worktree 만들기, 이 이슈 구현할 worktree), or describes in words, with no issue, a task to start on a new branch and worktree (이슈 없이 작업 시작, 이 작업으로 worktree 만들어줘), or pastes '[계획 의견] …' copied from an implementation plan page. QA fixes on release use start-qa-issue, hotfixes use start-hotfix-issue.
---

# start-dev-issue

Start developing a PLTF issue, or a task the user describes in words with no issue. Create a branch and a worktree for the work from `origin/develop` next to the repository the session runs in, record the PR target on the branch, move the session into the worktree and draft the implementation plan. The plan is an HTML document with figures, opened in the browser; the user comments on it, the comments are applied, and the user approves it. Jira is read only, and no PR is created or merged.

```
/start-dev-issue <issue URL | PLTF-123 | 123> [instructions]   # PLTF-123 조회 API는 다음 이슈로
/start-dev-issue <the task, in words>                          # no Jira issue
/start-dev-issue <'[계획 의견] …' copied from the plan document>   # refine the plan (step 7)
```

Speak to the user in their language. The Korean strings quoted below are the exact text the plan page's comment widget produces, or the wording to use with a Korean-speaking user.

## Fixed values

| Item | Value |
|---|---|
| cloudId / project | `gmdsoft.atlassian.net` / `PLTF` |
| Repository | The main checkout of the git repository the session runs in (step 1). `<repo>` below, `<name>` its folder name |
| Source folder | The folder that holds `<repo>`. `<src>` below |
| Worktree path | `<src>/<name>-<kebab>` |
| Plan document | `<src>/plans/<name>/<key>/plan.html`, `<key>` being the issue key, or `<kebab>` when there is no issue (outside the worktree, so it never lands in a commit; under `<name>`, so a story started in two repositories keeps two plans) |

`<kebab>` is **what** the issue title means, or the task when there is no issue, in 3–6 English kebab-case words. Leave out the issue key (`PLTF-123`) and prefixes such as `[백엔드]`; the key goes only in commit and PR titles, which carry none when there is no issue.

These values depend on the command that was called. `start-qa-issue` and `start-hotfix-issue` follow the procedure below unchanged and use the values of their own row: the base, branch, PR target and after-merge of the procedure are those values.

| Command | base | Branch | PR target | After merge |
|---|---|---|---|---|
| `start-dev-issue` | `develop` | `feature/<kebab>`; `bugfix/<kebab>` when the issue type is a bug, or the task with no issue fixes a defect | `develop` | none |
| `start-qa-issue` | `release` | `bugfix/<kebab>` (whatever the issue type) | `release` | merge this branch into `develop` too |
| `start-hotfix-issue` | the chosen `hotfix/v<version>` (start-hotfix-issue, "Choosing the hotfix branch") | `bugfix/<kebab>` (whatever the issue type) | `hotfix/v<version>` | merge `hotfix/v<version>` into `main`, `release` and `develop`, and tag `main` with `v<version>` |

## Procedure

### 1. Read the input
Text that starts with `[계획 의견]` goes to step 7, whichever of the three commands was called.

Otherwise the input holds an issue, instructions, or both. Turn `/browse/PLTF-123`, `selectedIssue=PLTF-123`, `PLTF-123` and a number that is the whole input or its first word (`123`, `123 조회 API는 빼고`) into `PLTF-123`; a number elsewhere is part of the instructions (`최대 100건`). Every other part of the input is the user's instructions. Sort each instruction:

| Instruction | Handling |
|---|---|
| What the work covers or how: a part to leave out, an approach, a constraint (`조회 API는 다음 이슈로`) | Shapes the scope in step 5, and goes under Decisions in the plan with the source `사용자 지시` |
| A value the procedure chooses, or a step it can do without: the branch name, stopping once the session is in the worktree, not opening the browser | Follow it, and show it in the one line of step 2 |
| Another base or PR target than the command's row (`release에서`) | Do not follow it. Name the command whose row matches (`start-qa-issue`, `start-hotfix-issue`) and ask |
| What "Never" below forbids (implementing before the plan is approved, writing to Jira, creating a PR) | Do not follow it. Say which line forbids it and ask how to go on |

- More than one issue key: develop the one the instructions start, and read a key they name only as a reference ("PLTF-120 참고") as a source in step 5. When it is unclear which one to develop, ask.
- No issue key, and the instructions describe a task: the work has no issue. Unless they already say so ("이슈 없이"), ask once, as choices (Claude Code: `AskUserQuestion`; without such a tool, a numbered list in the chat): `이슈 없이 진행` (recommended) or `이슈 키 입력`.
- No issue key and no task ("시작해줘"): ask for an issue or a description of the task.

Find `<repo>`. From inside one of its worktrees this still prints the main checkout:

```bash
git worktree list --porcelain | sed -n '1s/^worktree //p'
```

When it prints nothing, the session is not inside a git repository: ask for the repository's path and run the command there with `git -C <path>`.

### 2. Read the issue
Read it with `getJiraIssue` (fields: summary, issuetype, status, description, parent, subtasks, components). When the issue does not exist, say so and stop. With no issue, read nothing and go to the last item.
- When the title prefix (`[백엔드]`, `[프론트엔드]`, `[미들웨어]`) and components name only parts that `<repo>` does not hold, judged from its name and its `README` / `AGENTS.md`, tell the user the issue belongs to another repository and ask whether to create the worktree anyway.
- Decide the branch name, path, base and PR target and show them in one chat line, with `이슈 없음` when there is no issue and the instructions followed as procedure values. Do not ask; go on.

### 3. Create the worktree
Fetch `origin/<base>` and create the new branch on it. A local branch may be stale, so it is not used. With `--no-track`, `git pull` and `git push` never touch the base, and the reflog keeps `Created from origin/<base>`.

```bash
R=<repo>; SRC=$(dirname "$R"); name=$(basename "$R")
base=develop; br=feature/<kebab>; wt="$SRC/$name-<kebab>"; pr=develop; after=""   # after: the after-merge work (empty when none)
git -C "$R" fetch origin "$base" || exit 1
[ -e "$wt" ] && { echo "STOP: $wt already exists"; exit 1; }
git -C "$R" show-ref --verify --quiet "refs/heads/$br" && { echo "STOP: local branch $br already exists"; exit 1; }
git -C "$R" ls-remote --exit-code --heads origin "$br" >/dev/null && { echo "STOP: origin/$br already exists"; exit 1; }
git -C "$R" worktree add --no-track -b "$br" "$wt" "origin/$base" || exit 1
# The audit commands use this target for branch scope, including QA and hotfix branches.
git -C "$R" config "branch.$br.gh-merge-base" "$pr"
git -C "$R" config "branch.$br.description" "PR: $pr${after:+ · after merge: $after}"
```

On STOP, delete nothing. Show the path or branch that collides and ask whether to create under another name or to enter that worktree.

The PR target is recorded in the branch configuration for the day the PR is created: `gh pr create` without `--base` opens the PR against `gh-merge-base` (without the setting it opens against the repository's default branch, `main`). The after-merge work stays in the branch description (`git config branch.<branch>.description`).

### 4. Move the session
Use the tool that moves the session into a worktree when there is one (Claude Code: `EnterWorktree` with `path: <absolute worktree path>`).
- When it is refused (the session started outside `<repo>`, or already moved into another worktree), leave the worktree as it is, tell the user to open a new session with `cd <path> && claude`, and stop.
- An agent without such a tool (Codex and others) tells the user to open a new session with `cd <path> && <that agent's command>` (for example `codex`), and stops.

### 5. Plan the implementation
Inside the worktree, plan only. **Change no code before the user approves the plan.** The plan is the HTML document of step 6, not chat text. Do not use a plan mode that blocks file writes (Claude Code `EnterPlanMode`, another agent's plan mode): it cannot write that file.
1. Scope: a sub-task covers that issue only. A story covers its description and the sub-tasks of the part `<repo>` holds (`[백엔드]` in a backend repository). When there is a parent story, read its description too. The user's instructions (step 1) shape that scope; with no issue they are the whole scope.
2. Sources: read the document links in the "관련 문서" section of the issue's and the parent story's descriptions. Read Confluence with `getConfluenceContent` (`content_url`, `content_format: "markdown"`, `detail: "full"`); when `› <section title>` follows the link, read that section only. Read an artifact (`claude.ai/artifact/…`) the way the `planning-docs` skill of `yebali-work-skills` describes for artifact documents, with its corrected check items; when `› F-001 …` follows the link, read that feature only. When an artifact and its Confluence original are both linked, the artifact wins. Read the links and issue keys in the user's instructions the same way. The check items listed in the completion conditions are what the tests must cover. Carry the "완료 조건", "댓글 결정" and "확인 필요" sections into the plan as they are.
3. Code: follow the order the repository's `AGENTS.md` / `CLAUDE.md` sets (per-task docs, coding skills) and read the callers and tests of the code to change. Read here what the figures need as well: the Controller and the Request and Response DTOs of each API that changes, and the call path from the entry point to the repository and external calls.
4. A point the planning documents or the instructions leave open is never left in the plan as "pending": ask the user and settle it before writing the document.
5. Structure: choose the simplest code structure that meets the requirement. Decide it by applying "Code structure rules" below to the code read in item 3.

### 6. Write the plan document
Copy the template (`references/plan.html` in the start-dev-issue skill folder) and replace its sample content with this work's. Keep the template's `<style>`, SVG `<defs>` and section ids.

```bash
SK=<start-dev-issue skill folder>; P=<src>/plans/<name>/<key>
mkdir -p "$P"
FB="$SK/../draft-designs/references/feedback.js"   # comment widget (draft-designs skill)
if [ -f "$FB" ]; then sed "s#__FEEDBACK__#file://$(realpath "$FB")#" "$SK/references/plan.html" > "$P/plan.html"
else grep -v '__FEEDBACK__' "$SK/references/plan.html" > "$P/plan.html"; echo "no comment widget"; fi
```

When it prints `no comment widget`, replace the guidance at the end of this step with: "의견은 채팅에 적어 주세요. 이대로 좋으면 '승인'이라고 답하세요."

The sections come in this order. A section that does not apply is kept as one line ("API 변경 없음."), never removed.

| Section (template id) | Content |
|---|---|
| Header | The issue key (Jira link) and title, or `이슈 없음` and a title for the task; the branch, base and PR target, with the values of the row of the command that was called (`release` for `start-qa-issue`, `hotfix/v<version>` for `start-hotfix-issue`) |
| Summary (`summary`) | What changes and why, in 3 lines or fewer |
| API changes (`api`) | One table row per API added, changed or removed: method and path, request (parameters, body fields with type and default), response (status code and fields), permission and error codes. A change shows only the fields that change, before → after (`<del>`, `<ins>`). When the spec stays and only behavior changes, say so |
| Request flow (`flow`) | One sequence figure per API or entry point (scheduler, event listener) that changes. Under the figure, write only what the figure cannot show (transaction boundary, failure handling) |
| Code structure (`structure`) | One figure of boxes by layer: the classes this change touches, the classes on their call path, and the methods added or changed. The simplest structure ("Code structure rules" below). When the database changes, a "DB 변경" table under it (table, column, migration file) |
| Files to change (`files`) | Per file: added, changed or removed, and what it does, in one line. A new file also says why an existing file cannot hold it |
| Tests and verification (`tests`) | The tests to add or change and what each checks (the check-item numbers of the completion conditions, when there are any), and the verification commands to run |
| Decisions (`decisions`) | Decisions from the planning documents and their comments, the user's instructions (`사용자 지시`), and what item 4 of step 5 settled with the user. Each with its source |
| Footer | A `PR 대상: <PR target>` line and a `머지 뒤: <after merge>` line (drop the second when there is no after-merge work). They are read when the PR is created |

Text:
- Write the plan in the user's language; the template and its headings are Korean. In Korean, end each line as a note: "~임", "~함", "~으로 구현", "~ 추가", never the full "~입니다" / "~합니다".
- One fact per line. No background, no repetition, nothing the code already shows.
- Classes, methods, fields and paths are written in `<code>` by the names the code has or will have.

Code structure rules (a structure the repository's `AGENTS.md` / `CLAUDE.md` sets is never skipped for the sake of simplicity; simplify inside it):
- Changing an existing class, method or pattern comes first. A new class, interface, layer or setting is created only when the existing ones cannot do the work, with its reason in one line.
- An interface with one implementation, a layer that only forwards calls, a shared util or helper used in one place, and an extension point nothing needs now stay out of the plan.
- When two ways do the same work, take the one that creates less. When the more complex one is taken, write the reason under Decisions.
- A figure centers on the boxes added or changed. Of the unchanged classes on the call path, keep only those needed to follow the flow.

Figures:
- Draw inline `<svg>` by hand after the template's two figures (sequence, layered boxes). No figure library such as Mermaid, no external image file, no ASCII figure.
- Each box or step is one `<g id="…">` holding its `rect` and `text`. Ids are unique in the document, such as `flow-<figure>-s3` and `structure-c2`: a comment the user leaves by clicking a figure arrives with this id.
- Mark what is added, changed or removed with `class="add"`, `"mod"` or `"del"` on that `g`, and never write a color. An unchanged element has no class.
- Size each box so its text fits: at 13px a Latin letter or digit is 8px wide and a Hangul character 13px, plus 16px of padding on each side. Arrow text sits above its arrow and overlaps no other text or line. A figure's width (`viewBox`) is at most 940.
- A sequence figure draws one arrow per real call, between neighboring participants only; a response also returns one step at a time (Service → Controller → Client).
- At most 6 participants and 10 steps per figure. Beyond that, split the figure or fold the steps unrelated to this change into one.

After writing it, when Chrome is installed, take a screenshot and look at it yourself (overflowing text, overlaps, an empty figure) and fix what needs fixing. Without Chrome, skip this and say so in the report.

```bash
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --hide-scrollbars --window-size=1100,3000 --screenshot="$TMPDIR/plan-<key>.png" "file://$P/plan.html"
```

Open the document in the browser (macOS: `open "$P/plan.html"`). In the chat, write only the file's full path and a summary of 3 lines or fewer; do not restate the plan. Give this guidance and end the turn: "문서 오른쪽의 '의견'을 열어 글이나 그림을 고르고 의견을 적은 뒤, '복사'한 글을 채팅에 붙여 넣으세요. 이대로 좋으면 '승인'이라고 답하세요."

### 7. Apply comments and get approval
The text the user pastes looks like this:

```
[계획 의견] /Users/…/plans/<name>/PLTF-123/
■ plan.html
전체: 조회 API는 다음 이슈로 미룸
1. 「3. save(ReportAuditLog)」 text (#flow-download-s3 > text): 동기 저장 말고 이벤트로
2. rect (#structure-c3 > rect): 이 서비스 따로 둘 필요 있는지
```

- The target is `plan.html` in the folder of the first line. `전체:` is a comment on the whole plan; a numbered line is `label (CSS selector): comment`. Find the place by the selector (for a figure, the id of its `g`), and by the label's text when the selector finds nothing.
- Change every section the comment affects (the API table, both figures, the files, the tests), not only the place it was left on. Read more code when needed.
- A comment that is a question ("필요 있는지") is answered in the chat. When the plan depends on the answer, ask the user, settle it, then change the plan.
- Edit `plan.html` at the same path and raise `<html data-fb-round>` by 1, which clears the applied comments from the widget. Take the screenshot as in step 6 and open the document again. Report in one line per comment how it was applied, and end the turn.
- Comments given as plain chat sentences, without pasted text, are applied the same way.
- When the user approves ("승인", "이대로 진행"), implement from `plan.html` from then on. Comments without an approval mean asking for approval again on the changed document.

## Never

- Write to Jira (status, assignee, comments). The issue is read only.
- Create or merge a PR. The PR target and the after-merge work are only recorded in the branch configuration and the plan document.
- Change a branch or a file of the main checkout (`<repo>`). Only `fetch`, `worktree add` and the new branch's settings (`gh-merge-base`, `description`) happen there.
- Delete or overwrite a path or branch that already exists.
- Change code, commit or push before the plan is approved, or put the plan document inside the worktree.
