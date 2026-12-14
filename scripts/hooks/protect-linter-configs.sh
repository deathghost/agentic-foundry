#!/usr/bin/env bash
# Chặn agent sửa file cấu hình linter/rules/model-tiers.
#   Claude/OpenCode: nhận đường dẫn qua $1 hoặc stdin {"tool_input":{"file_path":...}}; chặn bằng exit 2 + stderr.
#   Antigravity (--agy): nhận stdin {"toolCall":{"args":{"Path":...}}}; luôn exit 0 và báo quyết định qua stdout
#   {"decision":"deny","reason":...}. agy coi exit khác 0 hoặc stdout không phải JSON là hook lỗi và CHO QUA.
set -euo pipefail

AGY=0
if [[ "${1:-}" == "--agy" ]]; then AGY=1; shift; fi

block() {
  if [[ "$AGY" -eq 1 ]]; then
    local msg=${1//\\/\\\\}; msg=${msg//\"/\\\"}
    printf '{"decision":"deny","reason":"%s"}\n' "$msg"
    exit 0
  fi
  echo "$1" >&2
  exit 2
}

TARGET_FILE="${1:-}"
if [[ -z "$TARGET_FILE" ]]; then
  INPUT=$(cat || true)
  if [[ -n "${AF_HOOK_DEBUG_FILE:-}" ]]; then printf '%s\n' "$INPUT" >> "$AF_HOOK_DEBUG_FILE"; fi
  # Claude/OpenCode gửi file_path; agy gửi đường dẫn trong toolCall.args (edit_file dùng "Path").
  TARGET_FILE=$(printf '%s' "$INPUT" | sed -n -E 's/.*"(file_path|filePath|Path|TargetFile|AbsolutePath|FilePath)"[[:space:]]*:[[:space:]]*"([^"]*)".*/\2/p' | head -n1)
fi

# [/\\]: nhận cả đường dẫn Windows (rules\x.md) khi script chạy qua Git Bash.
PROTECTED_PATTERN='(\.golangci\.yml|eslint\.config\.(js|mjs|cjs|ts)|\.eslintrc.*|stylelint\.config\..*|checkstyle\.xml|\.sqlfluff|tsconfig\.json|model-tiers\.yaml|rules[/\\].*\.md)$'

if [[ -n "$TARGET_FILE" && "$TARGET_FILE" =~ $PROTECTED_PATTERN ]]; then
  # Thông báo này là chỉ dẫn duy nhất agent nhận được khi bị chặn: nói rõ việc nên làm và những đường lách bị cấm.
  block "BLOCKED: Không được phép tự ý sửa file cấu hình linter/rules/model-tiers ($TARGET_FILE). Agent không được lách bằng lệnh shell, không được sửa hoặc tắt hook này (hooks/hooks.json, .claude/settings*.json, .agents/hooks.json, scripts/hooks/*, .opencode/plugins/*) và không được gợi ý user tắt hook. Hãy sửa code; nếu thật sự cần đổi config, đưa nội dung thay đổi (diff/snippet) để Tech Lead tự áp dụng hoặc đề xuất qua skill 11-retro-to-lint."
fi
if [[ "$AGY" -eq 1 ]]; then echo '{}'; fi
exit 0
