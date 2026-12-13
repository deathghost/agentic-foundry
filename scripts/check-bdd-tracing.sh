#!/usr/bin/env bash
set -euo pipefail

[[ ! -d features || ! -d docs/agentic-workflow/specs ]] && exit 0

# Fail if @ADR- is mistakenly used as Gherkin tag
if grep -rnE '@ADR-' features/ >/dev/null 2>&1; then
  echo "ERROR: Không được dùng tag @ADR- trong file .feature (chỉ dùng @BR- và @story-)." >&2
  exit 1
fi
exit 0
