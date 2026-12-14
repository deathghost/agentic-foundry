#!/usr/bin/env bash
# SessionStart hook của Claude Code (hooks/hooks.json).
#
# Khi cài bằng `claude plugin add`, Claude Code chỉ nạp skills/, agents/, commands/ và hooks/ của plugin.
# AGENTS.md (Hard Gates, model tiers, định tuyến skill, Zero-Bypass) KHÔNG được nạp, nên hook này in nó
# ra stdout để đưa vào ngữ cảnh phiên, kèm đường dẫn plugin để skill tìm được scripts/, agents/, rules/, linters/.
#
# Bỏ qua khi dự án đã có đúng AGENTS.md này (plugin được chép vào dự án, hoặc đang phát triển chính plugin):
# CLAUDE.md của dự án đã nạp AGENTS.md, in thêm lần nữa chỉ tốn token.
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
agents="$root/AGENTS.md"
[[ -f "$agents" ]] || exit 0

project="${CLAUDE_PROJECT_DIR:-$PWD}"
if [[ -f "$project/AGENTS.md" ]] && cmp -s "$project/AGENTS.md" "$agents"; then
  exit 0
fi

display_root="$root"
if command -v cygpath >/dev/null 2>&1; then
  display_root="$(cygpath -m "$root")"
fi

cat <<EOF
<agentic-foundry>
Plugin agentic-foundry đang bật. PLUGIN_ROOT = $display_root
Mọi đường dẫn scripts/, agents/, rules/, linters/, model-tiers.yaml trong skill và AGENTS.md là tương đối với PLUGIN_ROOT
khi dự án không có bản chép riêng (xem mục "Đường dẫn plugin" bên dưới).

EOF
cat "$agents"
echo "</agentic-foundry>"
