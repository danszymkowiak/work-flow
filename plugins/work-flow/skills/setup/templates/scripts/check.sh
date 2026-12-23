#!/usr/bin/env bash
# A thin wrapper over the Makefile, which holds every check (ADR 0005). The work-flow stop hook
# runs the fast form before a Claude Code session finishes.
#   scripts/check.sh --fast   format, lint, types, and the tests for what changed
#   scripts/check.sh          make check
set -uo pipefail

cd "$(dirname "$0")/.." || exit 2

# Python files changed against HEAD, staged or not, plus untracked ones.
changed_python() {
  {
    git diff --name-only --diff-filter=d HEAD -- '*.py' 2>/dev/null
    git ls-files --others --exclude-standard -- '*.py' 2>/dev/null
  } | sort -u
}

# Test files for the changed files: changed tests, and test_<name>.py for changed modules.
affected_tests() {
  local file name
  while IFS= read -r file; do
    [ -n "$file" ] || continue
    name=$(basename "$file" .py)
    case "$name" in
      test_* | *_test) echo "$file" ;;
      *) git ls-files -- "tests/**/test_${name}.py" "tests/test_${name}.py" ;;
    esac
  done < <(changed_python) | sort -u
}

fast() {
  local failed=0 tests=() test
  make --no-print-directory -k format-check lint types || failed=1
  while IFS= read -r test; do
    tests+=("$test")
  done < <(affected_tests)
  if [ "${#tests[@]}" -gt 0 ]; then
    uv run pytest -q "${tests[@]}" || failed=1
  else
    echo "== affected tests: none"
  fi
  return "$failed"
}

case "${1:-}" in
  --fast) fast ;;
  "") make --no-print-directory check ;;
  *)
    echo "usage: $0 [--fast]" >&2
    exit 2
    ;;
esac
