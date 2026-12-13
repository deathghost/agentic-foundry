#!/usr/bin/env bash
set -euo pipefail

for ref in main master origin/main origin/master; do
  if git rev-parse --verify --quiet "$ref" >/dev/null; then
    git merge-base "$ref" HEAD
    exit 0
  fi
done

git rev-list --max-parents=0 HEAD | tail -n 1
