#!/usr/bin/env bash
# Shared by both Kotlin checks. ROOT is the repository root.
# Downstream diagnostics use one path per line. Reject unsupported names before any write.
list_sources() {
  local f d
  if [ "$#" -eq 0 ]; then
    cd "$ROOT" || return 2
    find . -type f -name '*.kt' -not -path '*/build/*' \( -path '*/src/main/kotlin/*' -o -path '*/src/test/kotlin/*' \) -print0 |
      while IFS= read -r -d '' f; do
        [[ "$f" != *$'\n'* ]] || { echo "newline in Kotlin path" >&2; exit 2; }
        printf '%s\n' "${f#./}"
      done | sort
    return
  fi
  for f in "$@"; do
    case "$f" in *.kt) [ -f "$f" ] && [ ! -L "$f" ] || continue ;; *) continue ;; esac
    case "$f" in */*) d=${f%/*} ;; *) d=. ;; esac
    f=$(cd -- "$d" && pwd -P)/${f##*/} || return 2
    [[ "$f" != *$'\n'* ]] || { echo "newline in Kotlin path" >&2; return 2; }
    printf '%s\n' "${f#"$ROOT"/}"
  done
}
