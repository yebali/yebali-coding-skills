#!/usr/bin/env bash
# Lints the Go modules of a repository the way its CI does — the go-conventions done step and the Go pass of
# check-conventions run it. Run from anywhere inside the repo.
#
#   bash go-lint.sh           # the modules holding a .go file changed on this branch
#   bash go-lint.sh --all     # every module with eligible Go files
#   bash go-lint.sh --base REF  # override the comparison base, also for --list and --fix
#   bash go-lint.sh --list -z   # NUL-delimited output
#   bash go-lint.sh --fix     # first gofmt -w the in-scope .go files, then lint
#   bash go-lint.sh --list    # print the in-scope .go files, one per line, without generated ones; lint nothing
#
# In scope: .go files outside build/, vendor/ and testdata/ — changed on this branch, or every one with --all.
# The file list comes from common-conventions' changed-files.sh, which owns the base-branch detection.
#
# Per module: `make -C <module> lint` when its Makefile has a `lint:` target (what CI calls), otherwise
# `gofmt -l` on its in-scope files (the ones --fix formats), `go vet ./...` and `golangci-lint run` — with the
# configuration golangci-lint finds in the module or in a folder above it, or with ../assets/golangci.yml (the
# GO-8 linter set) when the repository has none for the module. Then `govulncheck ./...` when govulncheck is
# installed; without it the module's output says `govulncheck: not installed — skipped`.
#   → stdout: `== <module>` and the tool output per module, then `total: <failed modules>`.
#   → exit 0 clean or no Go module in scope (stdout says `no Go module in scope`), 1 a module failed (a lint
#     hit, or a vulnerability govulncheck reports), 2 a tool is missing (go, gofmt, golangci-lint, make) or
#     common-conventions is not installed — never read exit 2 as clean.
set -uo pipefail
fix=0; list=0; zero=0
scope=(-z)
while [ "$#" -gt 0 ]; do
  case "$1" in
    --all) scope+=(--all) ;;
    --base) shift; [ -n "${1:-}" ] || exit 2; scope+=(--base "$1") ;;
    --fix) fix=1 ;;
    --list) list=1 ;;
    -z|--null) zero=1 ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
  shift
done
if (( (zero && !list) || (list && fix) )); then
  echo "use -z with --list; --fix and --list are exclusive" >&2
  exit 2
fi

here=$(cd "$(dirname "$0")" && pwd -P)
cf=$here/../../common-conventions/scripts/changed-files.sh
[ -f "$cf" ] || { echo "go-lint: common-conventions is not installed beside go-conventions" >&2; exit 2; }
root=$(git rev-parse --show-toplevel) && cd "$root" || exit 2
tmp=$(mktemp -d) && mkdir "$tmp/own" || exit 2
trap 'rm -rf "$tmp"' EXIT
bash "$cf" "${scope[@]}" '\.go$' > "$tmp/raw" || exit 2

# Sets `dir` to the closest folder, from $1 up to the repository root, that holds one of the files named after it.
find_up() {
  local name
  dir=$1; shift
  while :; do
    for name; do [ ! -f "$dir/$name" ] || return 0; done
    [ "$dir" != . ] || return 1
    case "$dir" in */*) dir=${dir%/*} ;; *) dir=. ;; esac
  done
}

# Compute one list for display and formatting. Never split a path on whitespace.
while IFS= read -r -d '' f; do
  case "/$f" in */build/*|*/vendor/*|*/testdata/*) continue ;; esac
  if grep -qE '^// Code generated .* DO NOT EDIT\.$' "./$f"; then
    continue
  elif [ "$?" != 1 ]; then
    exit 2
  fi
  find_up "$f" go.mod || continue
  printf '%s\0' "$dir" >> "$tmp/modules" || exit 2
  # one file list per module, at the path of its go.mod, so the lists of nested modules never collide
  [ -d "$tmp/own/$dir" ] || mkdir -p "$tmp/own/$dir" || exit 2
  printf '%s\0' "$f" >> "$tmp/own/$dir/go.mod" || exit 2
  printf '%s\0' "$f" || exit 2
done < "$tmp/raw" > "$tmp/files" || exit 2

if [ "$list" = 1 ]; then
  if [ "$zero" = 1 ]; then cat "$tmp/files"; exit $?; fi
  while IFS= read -r -d '' f; do
    [[ "$f" != *$'\n'* ]] || { echo "newline in path; use --list -z" >&2; exit 2; }
    printf '%s\n' "$f" || exit 2
  done < "$tmp/files"
  exit 0
fi
[ -s "$tmp/files" ] || { echo "no Go module in scope"; exit 0; }
LC_ALL=C sort -zu "$tmp/modules" > "$tmp/unique" || exit 2
for t in go gofmt; do command -v "$t" >/dev/null || { echo "missing tool: $t" >&2; exit 2; }; done
if [ "$fix" = 1 ]; then
  xargs -0 gofmt -w -- < "$tmp/files" || exit 1
fi

failed=0
while IFS= read -r -d '' m; do
  echo "== $m"; ok=1
  if [ -f "$m/Makefile" ] && grep -qE '^lint:' "$m/Makefile"; then
    command -v make >/dev/null || { echo "missing tool: make" >&2; exit 2; }
    make -s -C "$m" lint || ok=0
  else
    out=$(xargs -0 gofmt -l -- < "$tmp/own/$m/go.mod") && [ -z "$out" ] || { echo "gofmt: $out"; ok=0; }
    (cd -- "$m" && go vet ./...) || ok=0
    command -v golangci-lint >/dev/null || { echo "missing tool: golangci-lint" >&2; exit 2; }
    # golangci-lint looks for its configuration in the module and then in each folder above it
    if find_up "$m" .golangci.yml .golangci.yaml .golangci.toml .golangci.json; then
      (cd -- "$m" && golangci-lint run) || ok=0
    else (cd -- "$m" && golangci-lint run --config "$here/../assets/golangci.yml") || ok=0; fi
  fi
  if command -v govulncheck >/dev/null; then
    (cd -- "$m" && govulncheck ./...); rc=$?
    # exit 3 = vulnerabilities found; any other failure (no network, no database) is reported, not counted
    if [ "$rc" = 3 ]; then ok=0; elif [ "$rc" != 0 ]; then echo "govulncheck: could not run (exit $rc)"; fi
  else
    echo "govulncheck: not installed — skipped"
  fi
  [ "$ok" = 1 ] || failed=$((failed + 1))
done < "$tmp/unique"
echo "total: $failed"
[ "$failed" = 0 ]
