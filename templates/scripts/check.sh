#!/usr/bin/env bash
# Every check for this repository, in one place.
#   scripts/check.sh --fast   while working: format, lint, types, tests for what changed
#   scripts/check.sh          before a commit: everything
# Tools run through `uv run` when the project uses uv, so their versions come from the lock file.
set -uo pipefail

cd "$(dirname "$0")/.." || exit 2

if command -v uv >/dev/null 2>&1 && [ -f uv.lock ]; then
  run=(uv run --quiet)
else
  run=()
fi

# Same extra rules as the pre-commit hook: broad except, try-except-pass, exception style,
# complexity, commented-out code, simplifiable code.
ruff_rules=BLE,S110,S112,TRY,C90,PLR,ERA,SIM,RET
whitelist=()
[ -f vulture_whitelist.py ] && whitelist=(vulture_whitelist.py)

failed=()

step() {
  local name=$1
  shift
  echo "== $name"
  # ${a[@]+"${a[@]}"} keeps an empty array safe under set -u in bash 3.2 (macOS).
  if ! ${run[@]+"${run[@]}"} "$@"; then
    failed+=("$name")
  fi
}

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
  step "format" ruff format --check
  step "lint" ruff check --extend-select "$ruff_rules"
  step "types" mypy --strict .
  local tests=() test
  while IFS= read -r test; do
    tests+=("$test")
  done < <(affected_tests)
  if [ "${#tests[@]}" -gt 0 ]; then
    step "affected tests" pytest -q "${tests[@]}"
  else
    echo "== affected tests: none"
  fi
}

full() {
  step "format" ruff format --check
  step "lint" ruff check --extend-select "$ruff_rules"
  step "types" mypy --strict .
  step "tests" pytest -q
  step "import contracts" lint-imports
  step "semgrep" semgrep --quiet --error --metrics=off --config semgrep/work-flow.yml .
  step "dead code" vulture . ${whitelist[@]+"${whitelist[@]}"}
  step "dependencies" deptry .
  step "complexity" xenon --max-absolute B --max-modules A --max-average A .
}

case "${1:-}" in
  --fast) fast ;;
  "") full ;;
  *)
    echo "usage: $0 [--fast]" >&2
    exit 2
    ;;
esac

if [ "${#failed[@]}" -gt 0 ]; then
  echo "FAILED: ${failed[*]}" >&2
  exit 1
fi
echo "all checks passed"
