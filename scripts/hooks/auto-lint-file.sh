#!/usr/bin/env bash
set -euo pipefail

TARGET_FILE="${1:-}"
if [[ -z "$TARGET_FILE" ]]; then
  INPUT=$(cat || true)
  TARGET_FILE=$(printf '%s' "$INPUT" | sed -n 's/.*"file_path"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p' | head -n1)
fi

[[ -z "$TARGET_FILE" || ! -f "$TARGET_FILE" ]] && exit 0

case "$TARGET_FILE" in
  *.go)
    command -v golangci-lint >/dev/null && golangci-lint run "$(dirname "$TARGET_FILE")"
    ;;
  *.ts|*.tsx|*.jsx|*.vue)
    [[ -f package.json ]] && npx --no-install eslint "$TARGET_FILE"
    ;;
  *.css|*.scss)
    [[ -f package.json ]] && npx --no-install stylelint "$TARGET_FILE"
    ;;
  *.sql)
    command -v sqlfluff >/dev/null && sqlfluff lint "$TARGET_FILE"
    ;;
  *.java)
    [[ -f pom.xml ]] && mvn -q checkstyle:check -Dcheckstyle.includeTestSourceDirectory=false
    ;;
esac
