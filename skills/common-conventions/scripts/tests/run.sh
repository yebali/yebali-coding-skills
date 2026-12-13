#!/usr/bin/env bash
# Self-check for changed-files.sh. Builds a throwaway git repo; needs git only.
# Prints PASS/FAIL per case; exits 1 on any failure.
#
#   bash scripts/tests/run.sh
set -uo pipefail
S=$(cd "$(dirname "$0")/.." && pwd -P)
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
cd "$T" || exit 1
commit() { git -c user.name=t -c user.email=t@t -c commit.gpgsign=false -c core.hooksPath=/dev/null commit -qm "$1"; }
fail=0
check() {  # name expected actual
  if [ "$2" = "$3" ]; then echo "PASS  $1"; else printf 'FAIL  %s\n  expected: %s\n  actual:   %s\n' "$1" "$2" "$3"; fail=1; fi
}
list() { bash "$S/changed-files.sh" "$@" 2>/dev/null | tr '\n' ' '; }

mkdir -p a && echo 1 > a/Base.kt && echo 1 > a/base.go
git init -q && git symbolic-ref HEAD refs/heads/main && git add -A && commit base
git checkout -q -b feature
echo 1 > a/Committed.kt && git add -A && commit feature
echo 1 > a/New.kt; echo 1 > a/new.go; echo 2 >> a/Base.kt; echo '# a' > a/README.md

check "branch: committed, modified and untracked, by pattern" "a/Base.kt a/Committed.kt a/New.kt " "$(list '\.kt$')"
check "branch: another pattern" "a/new.go " "$(list '\.go$')"
check "branch: base on stderr" "base: main" "$(bash "$S/changed-files.sh" '\.kt$' 2>&1 >/dev/null)"
check "--all: every matching file" "a/Base.kt a/Committed.kt a/New.kt " "$(list --all '\.kt$')"
check "--all: no base line" "" "$(bash "$S/changed-files.sh" --all '\.kt$' 2>&1 >/dev/null)"
bash "$S/changed-files.sh" >/dev/null 2>&1; check "missing pattern exits 2" "2" "$?"

# Test paths as byte sequences, independently of Git's quotePath setting.
mkdir -p "a/space dir"
printf x > "a/space dir/주문.kt"
printf x > $'a/one\ntwo.kt'
git add "a/space dir/주문.kt"
git config core.quotePath true
printf '%s\0' $'a/one\ntwo.kt' "a/space dir/주문.kt" > expected
for mode in '' --all; do
  bash "$S/changed-files.sh" $mode -z '주문|two' >actual 2>/dev/null && cmp -s expected actual
  check "literal paths -z $mode" 0 "$?"
done
check "empty scope is clean" "" "$(list '\.java$')"
for args in '[' '--base missing .' '--all --base main .'; do
  bash "$S/changed-files.sh" $args >/dev/null 2>&1
  check "invalid input $args" 2 "$?"
done
git add -A && commit paths && git branch -f main HEAD
git checkout -qb release
echo release > release.kt && git add release.kt && commit release
git checkout -qb bugfix/example
check "no release drift" "" "$(list '\.kt$')"
echo fix > fix.kt && git add fix.kt && commit fix
check "QA changes only" "fix.kt " "$(list '\.kt$')"
git config branch.bugfix/example.gh-merge-base main
check "issue target before inference" "fix.kt release.kt " "$(list '\.kt$')"
check "explicit base before issue target" "fix.kt " "$(list --base release '\.kt$')"
git checkout -qb hotfix/v2
echo patch > patch.kt && git add patch.kt && commit patch
git checkout -qb bugfix/hot
check "hotfix branch starts empty" "" "$(list '\.kt$')"
echo new > fresh.kt && git add fresh.kt && commit fresh
check "hotfix changes only" "fresh.kt " "$(list '\.kt$')"
mv fresh.kt moved.kt
check "uncommitted rename omits the old path" "moved.kt " "$(list '\.kt$')"
mkdir -p outside
(cd outside && GIT_DIR=absent bash "$S/changed-files.sh" --all . >/dev/null 2>&1)
check "Git failure cannot pass as empty" 2 "$?"

# Two different parents of a merge can be equally near.
mv moved.kt fresh.kt
git checkout -qb hotfix/alternative hotfix/v2^
echo alt > alt.kt && git add alt.kt && commit alt
git checkout -qb bugfix/merge hotfix/v2
git -c user.name=t -c user.email=t@t -c commit.gpgsign=false -c core.hooksPath=/dev/null merge -q --no-edit hotfix/alternative
bash "$S/changed-files.sh" -z '\.kt$' >actual 2>diagnostics
check "ambiguous merge bases warn" 1 "$(grep -c 'warning: ambiguous bases' diagnostics)"
check "inference names the chosen base" 1 "$(grep -c '^base: hotfix/' diagnostics)"

exit "$fail"
