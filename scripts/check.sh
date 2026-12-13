#!/usr/bin/env bash
# Run from a checkout with release tags available. A failed suite must fail the job.
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -B scripts/check_skills.py "$@"
python3 -B -m unittest discover -s scripts -p 'test_*.py'
for stack in common kotlin spring go; do
  echo "== $stack"
  bash "skills/$stack-conventions/scripts/tests/run.sh"
done
