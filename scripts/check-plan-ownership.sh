#!/usr/bin/env bash
# Kiểm tra quyền sở hữu BR/ADR trong plan (Bước 05-to-plan).
#
#   check-plan-ownership.sh <doc-id>   Chế độ gate (skill gọi): exit 0 khi đạt, 1 khi có lỗi.
#   check-plan-ownership.sh --hook     Chế độ PostToolUse: đọc JSON từ stdin, chỉ kiểm tra khi file vừa sửa là
#                                      docs/agentic-workflow/plans/<doc-id>.md; lỗi → exit 2 để agent thấy và sửa.
#
# Quy tắc cho plans/<doc-id>.md:
#   - Mỗi task là một heading "### Task N: ..." và có đúng một dòng "Owns: ..." liệt kê BR/ADR nó chịu trách nhiệm.
#   - Mỗi BR-ID trong specs/<doc-id>.md và mỗi ADR-ID trong tech-designs/<doc-id>.md do ĐÚNG MỘT task sở hữu.
#   - Mọi ID trên dòng Owns phải có trong spec/tech-design (không có ID treo).
# NFR không nằm trong phạm vi gate này. ID phải kết thúc bằng chữ số (để không bắt nhầm chữ "BR-ID").
set -euo pipefail

MODE="gate"
DOC_ID="${1:-}"
if [[ "$DOC_ID" == "--hook" ]]; then
  MODE="hook"
  INPUT="$(cat || true)"
  FILE=$(printf '%s' "$INPUT" | sed -n 's/.*"file_path"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p' | head -n1 | sed 's#\\\\#/#g')
  if [[ "$FILE" =~ docs/agentic-workflow/plans/([^/]+)\.md$ ]]; then
    DOC_ID="${BASH_REMATCH[1]}"
  else
    exit 0
  fi
fi

if [[ -z "$DOC_ID" ]]; then
  echo "Dùng: check-plan-ownership.sh <doc-id>" >&2
  exit 1
fi

PLAN="docs/agentic-workflow/plans/$DOC_ID.md"
SPEC="docs/agentic-workflow/specs/$DOC_ID.md"
DESIGN="docs/agentic-workflow/tech-designs/$DOC_ID.md"
fail() { if [[ "$MODE" == "hook" ]]; then exit 2; else exit 1; fi; }

if [[ ! -f "$PLAN" ]]; then
  echo "ERROR: Không tìm thấy plan: $PLAN" >&2
  fail
fi
if [[ ! -f "$SPEC" ]]; then
  [[ "$MODE" == "hook" ]] && exit 0
  echo "ERROR: Không tìm thấy spec: $SPEC" >&2
  exit 1
fi

ids_in() { grep -oE "$1-[A-Z0-9_-]*[0-9]" "$2" 2>/dev/null | sort -u || true; }

DECLARED="$( { ids_in BR "$SPEC"; [[ -f "$DESIGN" ]] && ids_in ADR "$DESIGN"; } | sort -u )"
OWNS_LINES="$(grep -E '^[[:space:]*-]*(\*\*)?Owns(\*\*)?[[:space:]]*:' "$PLAN" || true)"
OWNED="$(printf '%s\n' "$OWNS_LINES" | grep -oE '(BR|ADR)-[A-Z0-9_-]*[0-9]' || true)"
TASKS=$(grep -cE '^### Task [0-9]+' "$PLAN" || true)
OWNS_COUNT=$(printf '%s' "$OWNS_LINES" | grep -c 'Owns' || true)

errors=0
if [[ "$TASKS" -eq 0 ]]; then
  echo "ERROR: $PLAN không có heading '### Task N: ...'." >&2
  errors=1
elif [[ "$OWNS_COUNT" -ne "$TASKS" ]]; then
  echo "ERROR: $PLAN có $TASKS task nhưng $OWNS_COUNT dòng 'Owns:' (mỗi task cần đúng một dòng)." >&2
  errors=1
fi

while IFS= read -r id; do
  [[ -z "$id" ]] && continue
  n=$(printf '%s\n' "$OWNED" | grep -cxF "$id" || true)
  if [[ "$n" -eq 0 ]]; then
    echo "ERROR: $id chưa được task nào sở hữu (thêm vào dòng Owns: của task hiện thực nó)." >&2
    errors=1
  elif [[ "$n" -gt 1 ]]; then
    echo "ERROR: $id bị $n task cùng sở hữu (chỉ một task được Owns)." >&2
    errors=1
  fi
done <<< "$DECLARED"

while IFS= read -r id; do
  [[ -z "$id" ]] && continue
  if ! printf '%s\n' "$DECLARED" | grep -qxF "$id"; then
    echo "ERROR: $id trên dòng Owns: không có trong spec/tech-design của $DOC_ID (ID treo)." >&2
    errors=1
  fi
done <<< "$(printf '%s\n' "$OWNED" | sort -u)"

if [[ "$errors" -ne 0 ]]; then
  fail
fi
echo "OK: $PLAN — mọi BR/ADR do đúng một task sở hữu."
exit 0
