#!/usr/bin/env bash
# Runs `uv run semgrep` with its settings, log and version cache in a temp folder, so semgrep
# writes nothing under $HOME and runs inside Claude Code's sandbox. Scans also need
# --metrics=off --disable-version-check to stay off the network; `semgrep test` (not the
# older `semgrep --test`, whose multiprocessing forkserver needs a Unix socket) makes no
# network calls.
set -euo pipefail

state=$(mktemp -d)
trap 'rm -rf "$state"' EXIT
export XDG_CONFIG_HOME="$state"
export SEMGREP_SETTINGS_FILE="$state/settings.yml"
export SEMGREP_LOG_FILE="$state/semgrep.log"
export SEMGREP_VERSION_CACHE_PATH="$state/semgrep_version"

uv run semgrep "$@"
