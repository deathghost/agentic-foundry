#!/usr/bin/env bash
# Điểm vào chung cho hook của Claude Code (hooks/hooks.json): run-hook.sh <tên-hook>
#
# Claude Code chạy lệnh hook bằng bash trên mọi hệ điều hành (Windows dùng Git Bash),
# với thư mục làm việc là root của DỰ ÁN, không phải root plugin. Vì vậy script tự tìm
# đường dẫn tuyệt đối của mình rồi gọi đúng bản:
#   - Có powershell.exe/pwsh → chạy bản .ps1 (đọc được đường dẫn Windows có "\" trong JSON).
#   - Không có → chạy bản .sh.
# stdin (JSON của hook) được chuyển nguyên cho script con; exit code giữ nguyên.
set -euo pipefail
# ${arr[@]+"${arr[@]}"}: mảng rỗng với set -u lỗi "unbound variable" trên bash < 4.4 (macOS dùng bash 3.2).

name="${1:-}"
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Script kiểm tra (check-*) chạy được cả độc lập lẫn làm hook, nên cần cờ để biết đang ở chế độ hook.
sh_args=(); ps_args=()
case "$name" in
  protect-linter-configs|auto-lint-file) base="$here/$name" ;;
  check-bdd-tracing|check-plan-ownership) base="$here/../$name"; sh_args=(--hook); ps_args=(-Hook) ;;
  *) echo "run-hook.sh: hook không hợp lệ: '$name'" >&2; exit 1 ;;
esac

ps_path="$base.ps1"
if command -v cygpath >/dev/null 2>&1; then
  ps_path="$(cygpath -w "$base.ps1")"
fi

if command -v powershell.exe >/dev/null 2>&1; then
  exec powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$ps_path" ${ps_args[@]+"${ps_args[@]}"}
elif command -v pwsh >/dev/null 2>&1; then
  exec pwsh -NoProfile -ExecutionPolicy Bypass -File "$ps_path" ${ps_args[@]+"${ps_args[@]}"}
else
  exec bash "$base.sh" ${sh_args[@]+"${sh_args[@]}"}
fi
