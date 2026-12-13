#!/usr/bin/env bash
set -euo pipefail

TARGET_FILE="${1:-}"
if [[ -z "$TARGET_FILE" ]]; then
  INPUT=$(cat || true)
  TARGET_FILE=$(printf '%s' "$INPUT" | sed -n 's/.*"file_path"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p' | head -n1)
fi

PROTECTED_PATTERN='(\.golangci\.yml|eslint\.config\.(js|mjs|cjs|ts)|\.eslintrc.*|stylelint\.config\..*|checkstyle\.xml|\.sqlfluff|tsconfig\.json|model-tiers\.yaml|rules/.*\.md)$'

if [[ -n "$TARGET_FILE" && "$TARGET_FILE" =~ $PROTECTED_PATTERN ]]; then
  echo "BLOCKED: Không được phép tự ý sửa file cấu hình linter/rules/model-tiers ($TARGET_FILE) để vượt qua kiểm tra. Hãy sửa code hoặc báo cho Tech Lead." >&2
  exit 2
fi
