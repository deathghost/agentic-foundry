#!/usr/bin/env bash
set -euo pipefail

[[ ! -d docs/agentic-workflow/plans ]] && exit 0

for plan in docs/agentic-workflow/plans/*.md; do
  [[ ! -f "$plan" ]] && continue
  if grep -qE '^### Task ' "$plan" && ! grep -qE 'Owns:' "$plan"; then
    echo "WARN: Plan $plan có Task nhưng chưa khai báo dòng 'Owns: BR-..., ADR-...'." >&2
  fi
done
exit 0
