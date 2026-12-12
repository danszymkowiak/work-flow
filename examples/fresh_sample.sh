#!/usr/bin/env bash
# Copy examples/sample_repo to a new directory and make it a git repository with one commit,
# so skills and templates can be tried without touching this repository.
# Usage: examples/fresh_sample.sh <new-directory>
set -euo pipefail

if [ $# -ne 1 ]; then
  echo "usage: $0 <new-directory>" >&2
  exit 2
fi
dest=$1
if [ -e "$dest" ]; then
  echo "error: $dest already exists" >&2
  exit 1
fi

here=$(cd "$(dirname "$0")" && pwd)
cp -r "$here/sample_repo" "$dest"
git -C "$dest" init -q -b main
git -C "$dest" add -A
git -C "$dest" -c user.name=sample -c user.email=sample@example.invalid commit -q -m "Sample repo"
echo "$dest"
