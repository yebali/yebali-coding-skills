#!/usr/bin/env bash
# List matching repo-relative files. Use -z when passing paths to another command.
# Exit 0 includes an empty set. Exit 2 means the scope could not be determined.
set -uo pipefail
fail() { echo "changed-files: $*" >&2; exit 2; }
usage() { fail "usage: changed-files.sh [--all | --base REF] [-z] '<ERE>'"; }
all=0; zero=0; base=""
while [ "$#" -gt 0 ]; do
  case "$1" in
    --all) all=1 ;;
    --base) shift; [ -n "${1:-}" ] || usage; base=$1 ;;
    -z|--null) zero=1 ;;
    --) shift; break ;;
    -*) usage ;;
    *) break ;;
  esac
  shift
done
[ "$#" = 1 ] && [ -n "$1" ] || usage
[ "$all" = 0 ] || [ -z "$base" ] || usage
pattern=$1
[[ "" =~ $pattern ]] || [ "$?" = 1 ] || fail "invalid pattern: $pattern"
root=$(git rev-parse --show-toplevel) && cd "$root" || fail "not in a work tree"
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT

# The issue starters store the PR target on the branch. Prefer its remote copy.
choose_base() {
  local cur configured c mb ahead best=-1 tied=""
  cur=$(git symbolic-ref --short -q HEAD) || cur=""
  if [ -z "$base" ] && [ -n "$cur" ]; then
    configured=$(git config --get "branch.$cur.gh-merge-base") || [ "$?" = 1 ] || exit 2
    if [ -n "$configured" ]; then
      base=$configured
      if git show-ref --verify --quiet "refs/remotes/origin/$configured"; then base=origin/$configured; fi
    fi
  fi
  if [ -n "$base" ]; then
    target=$(git rev-parse --verify --quiet --end-of-options "$base^{commit}") || fail "unknown base: $base"
    anchor=$(git merge-base "$target" HEAD) || fail "no common commit with $base"
    return
  fi
  git for-each-ref --format='%(refname:short)' refs/heads refs/remotes/origin > "$tmp/refs" || exit 2
  while IFS= read -r c; do
    [ "$c" != "$cur" ] || continue
    case "${c#origin/}" in develop|main|master|release|hotfix/*) ;; *) continue ;; esac
    mb=$(git merge-base "$c" HEAD) || { [ "$?" = 1 ] && continue; exit 2; }
    ahead=$(git rev-list --count "$mb..HEAD") || exit 2
    if [ "$best" -lt 0 ] || [ "$ahead" -lt "$best" ]; then
      best=$ahead; base=$c; anchor=$mb; tied=""
    elif [ "$ahead" = "$best" ] && [ "$mb" != "$anchor" ]; then
      tied="$tied $c"
    fi
  done < "$tmp/refs"
  [ -z "$tied" ] || echo "warning: ambiguous bases $base$tied; use --base to confirm" >&2
}

anchor=""
if [ "$all" = 1 ]; then
  git ls-files -z --cached --others --exclude-standard > "$tmp/paths" || exit 2
else
  if git rev-parse --quiet --verify HEAD >/dev/null; then
    choose_base
    if [ -n "$anchor" ]; then
      git diff --name-only --diff-filter=d -z "$anchor" HEAD -- > "$tmp/paths" || exit 2
    fi
    git diff --name-only --diff-filter=d -z HEAD -- >> "$tmp/paths" || exit 2
  else
    [ -z "$base" ] || fail "cannot compare an unborn HEAD to $base"
    git ls-files -z --cached > "$tmp/paths" || exit 2
  fi
  git ls-files -z --others --exclude-standard >> "$tmp/paths" || exit 2
  echo "base: ${base:-none}" >&2
fi

LC_ALL=C sort -zu "$tmp/paths" > "$tmp/sorted" || exit 2
while IFS= read -r -d '' f; do
  [[ -f "$f" && ! -L "$f" && "$f" =~ $pattern ]] || continue
  if [ "$zero" = 1 ]; then
    printf '%s\0' "$f" || exit 2
  else
    [[ "$f" != *$'\n'* ]] || fail "newline in path; use -z"
    printf '%s\n' "$f" || exit 2
  fi
done < "$tmp/sorted"
exit 0
