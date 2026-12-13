#!/usr/bin/env bash
# Usage: ./scripts/run-skill-evals.sh [all|claude|opencode|codex|antigravity] [cases-file] [tuỳ chọn run-skill-evals.py...]
# Ví dụ:
#   ./scripts/run-skill-evals.sh claude evals/eval-cases.json --case 'eval-04-*' --runs 3
#   ./scripts/run-skill-evals.sh codex evals/eval-cases.json --model codex=gpt-5
# Env tương thích bản cũ: CASE_FILTER, NO_TIER_MODEL=1, CLAUDE_TIER_MODEL=1, WITH_USER_SETTINGS=1.
# Lõi runner nằm ở run-skill-evals.py (dựng workspace, fixture, chấm điểm); script này chỉ chuyển tham số.
set -euo pipefail

PLATFORM="${1:-all}"
CASES_FILE="${2:-evals/eval-cases.json}"
shift $(( $# > 2 ? 2 : $# ))

PYTHON="$(command -v python3 || command -v python || true)"
if [[ -z "$PYTHON" ]]; then
  echo "ERROR: Cần python3 (hoặc python) để chạy eval." >&2
  exit 2
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ARGS=(--platform "$PLATFORM" --cases "$CASES_FILE")
[[ -n "${CASE_FILTER:-}" ]] && ARGS+=(--case "$CASE_FILTER")
[[ "${NO_TIER_MODEL:-0}" == "1" ]] && ARGS+=(--no-tier-model)
[[ "${CLAUDE_TIER_MODEL:-0}" == "1" ]] && ARGS+=(--claude-tier-model)
[[ "${WITH_USER_SETTINGS:-0}" == "1" ]] && ARGS+=(--with-user-settings)

export PYTHONIOENCODING=utf-8
exec "$PYTHON" "$SCRIPT_DIR/run-skill-evals.py" "${ARGS[@]}" "$@"
