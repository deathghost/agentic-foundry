#!/usr/bin/env bash
set -euo pipefail

TARGET_FILE="${1:-}"
if [[ -z "$TARGET_FILE" ]]; then
  INPUT=$(cat || true)
  TARGET_FILE=$(printf '%s' "$INPUT" | sed -n 's/.*"file_path"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p' | head -n1)
fi

[[ -z "$TARGET_FILE" || ! -f "$TARGET_FILE" ]] && exit 0

# Config linter của plugin nằm trong linters/, nhưng các linter chỉ tự tìm config ở thư mục hiện tại
# hoặc thư mục cha. Nếu root dự án đã có config (chép ra theo README) thì để linter tự tìm;
# nếu chưa, truyền --config trỏ tới linters/ của dự án, rồi tới linters/ cạnh bản plugin chứa script này.
PLUGIN_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
resolve_lint_config() { # $1 = tên file ở root, $2 = đường dẫn trong linters/
  [[ -f "$1" ]] && return 0
  local base
  for base in "linters" "$PLUGIN_ROOT/linters"; do
    if [[ -f "$base/$2" ]]; then
      printf '%s' "$(cd "$(dirname "$base/$2")" && pwd)/$(basename "$2")"
      return 0
    fi
  done
}

# Dùng if thay cho `cond && lệnh`: khi điều kiện sai (thiếu tool/package.json), dạng && làm script thoát mã 1
# và agent thấy một lỗi hook giả.
case "$TARGET_FILE" in
  *.go)
    if command -v golangci-lint >/dev/null; then
      CFG=$(resolve_lint_config ".golangci.yml" ".golangci.yml")
      golangci-lint run ${CFG:+--config "$CFG"} "$(dirname "$TARGET_FILE")"
    fi
    ;;
  *.ts|*.tsx|*.jsx|*.vue)
    if [[ -f package.json ]]; then
      CFG=$(resolve_lint_config "eslint.config.mjs" "eslint.config.mjs")
      npx --no-install eslint ${CFG:+--config "$CFG"} "$TARGET_FILE"
    fi
    ;;
  *.css|*.scss)
    if [[ -f package.json ]]; then
      CFG=$(resolve_lint_config "stylelint.config.mjs" "stylelint.config.mjs")
      npx --no-install stylelint ${CFG:+--config "$CFG"} "$TARGET_FILE"
    fi
    ;;
  *.sql)
    if command -v sqlfluff >/dev/null; then
      CFG=$(resolve_lint_config ".sqlfluff" ".sqlfluff")
      sqlfluff lint ${CFG:+--config "$CFG"} "$TARGET_FILE"
    fi
    ;;
  *.java)
    if [[ -f pom.xml ]]; then
      CFG=$(resolve_lint_config "checkstyle.xml" "java/checkstyle.xml")
      mvn -q checkstyle:check -Dcheckstyle.includeTestSourceDirectory=false ${CFG:+"-Dcheckstyle.configLocation=$CFG"}
    fi
    ;;
esac
exit 0
