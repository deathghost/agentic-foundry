#!/usr/bin/env bash
# Kiểm tra traceability của living docs Gherkin (Bước 03-write-bdd).
#
#   check-bdd-tracing.sh             Kiểm tra mọi file features/**/*.feature. Exit 0 đạt, 1 có lỗi.
#   check-bdd-tracing.sh <doc-id>    Như trên, thêm: mỗi BR-ID trong specs/<doc-id>.md có >= 1 Rule gắn @BR tương ứng.
#   check-bdd-tracing.sh --hook      Chế độ PostToolUse: chỉ chạy khi file vừa sửa là .feature; lỗi → exit 2.
#
# Quy tắc:
#   - Mỗi "Rule:" có đúng MỘT tag @BR-... ngay phía trên.
#   - Mỗi BR-ID chỉ gắn cho MỘT Rule trong toàn bộ features/.
#   - Mọi @BR-/@NFR- phải được khai báo trong docs/agentic-workflow/specs/*.md (feature không tự tạo ID).
#   - Không dùng @ADR- làm tag (ADR chỉ được nhắc trong comment/docstring).
set -euo pipefail

MODE="gate"
DOC_ID="${1:-}"
if [[ "$DOC_ID" == "--hook" ]]; then
  MODE="hook"
  DOC_ID=""
  INPUT="$(cat || true)"
  FILE=$(printf '%s' "$INPUT" | sed -n 's/.*"file_path"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p' | head -n1)
  [[ "$FILE" == *.feature ]] || exit 0
fi
fail() { if [[ "$MODE" == "hook" ]]; then exit 2; else exit 1; fi; }

SPECS_DIR="docs/agentic-workflow/specs"
if [[ ! -d features ]]; then
  if [[ -n "$DOC_ID" ]]; then
    echo "ERROR: Chưa có thư mục features/." >&2
    exit 1
  fi
  exit 0
fi

# while-read thay cho mapfile: macOS dùng bash 3.2, không có mapfile.
FEATURES=()
while IFS= read -r f; do FEATURES+=("$f"); done < <(find features -type f -name '*.feature' | sort)
[[ ${#FEATURES[@]} -eq 0 && -z "$DOC_ID" ]] && exit 0

DECLARED="$(cat "$SPECS_DIR"/*.md 2>/dev/null | grep -oE '(BR|NFR)-[A-Z0-9_-]*[0-9]' | sort -u || true)"

# Mỗi dòng: RULE<TAB>file:line<TAB>số tag BR<TAB>các BR-ID | ADRTAG<TAB>file:line | TAG<TAB>file:line<TAB>ID (đọc vào kind/where/a/b)
SCAN="$(awk '
  FNR == 1 { tags = "" }
  {
    line = $0; sub(/^[ \t]+/, "", line)
    if (line ~ /^@/) {
      tags = tags " " line
      if (line ~ /@ADR-/) printf "ADRTAG\t%s:%d\n", FILENAME, FNR
      n = split(line, parts, /[ \t]+/)
      for (i = 1; i <= n; i++) if (parts[i] ~ /^@(BR|NFR)-/) printf "TAG\t%s:%d\t%s\n", FILENAME, FNR, substr(parts[i], 2)
      next
    }
    if (line ~ /^Rule:/) {
      ids = ""; count = 0
      n = split(tags, parts, /[ \t]+/)
      for (i = 1; i <= n; i++) if (parts[i] ~ /^@BR-/) { count++; ids = ids " " substr(parts[i], 2) }
      printf "RULE\t%s:%d\t%d\t%s\n", FILENAME, FNR, count, ids
    }
    if (line != "" && line !~ /^#/) tags = ""
  }
' ${FEATURES[@]+"${FEATURES[@]}"} /dev/null 2>/dev/null || true)"

errors=0
while IFS=$'\t' read -r kind where a b; do
  case "$kind" in
    ADRTAG)
      echo "ERROR: $where dùng tag @ADR- (ADR chỉ nhắc trong comment, không làm tag)." >&2; errors=1 ;;
    RULE)
      if [[ "$a" -ne 1 ]]; then
        echo "ERROR: $where Rule: cần đúng 1 tag @BR-... ngay phía trên (đang có $a)." >&2; errors=1
      fi ;;
    TAG)
      if ! printf '%s\n' "$DECLARED" | grep -qxF "$a"; then
        echo "ERROR: $where tag @$a không có trong $SPECS_DIR/*.md (feature không được tự tạo ID)." >&2; errors=1
      fi ;;
  esac
done <<< "$SCAN"

RULE_BRS="$(printf '%s\n' "$SCAN" | awk -F'\t' '$1 == "RULE" && $3 == 1 { gsub(/^ +/, "", $4); print $4 }')"
while IFS= read -r dup; do
  [[ -z "$dup" ]] && continue
  echo "ERROR: $dup được gắn cho nhiều hơn một Rule (mỗi BR-ID chỉ một Rule)." >&2; errors=1
done <<< "$(printf '%s\n' "$RULE_BRS" | grep -v '^$' | sort | uniq -d)"

if [[ -n "$DOC_ID" ]]; then
  SPEC="$SPECS_DIR/$DOC_ID.md"
  if [[ ! -f "$SPEC" ]]; then
    echo "ERROR: Không tìm thấy spec: $SPEC" >&2; errors=1
  else
    while IFS= read -r br; do
      [[ -z "$br" ]] && continue
      if ! printf '%s\n' "$RULE_BRS" | grep -qxF "$br"; then
        echo "ERROR: $br trong $SPEC chưa có Rule nào gắn @$br." >&2; errors=1
      fi
    done <<< "$(grep -oE 'BR-[A-Z0-9_-]*[0-9]' "$SPEC" | sort -u || true)"
  fi
fi

if [[ "$errors" -ne 0 ]]; then
  fail
fi
echo "OK: features/ — tag BR/NFR hợp lệ${DOC_ID:+, mọi BR của $DOC_ID đã có Rule}."
exit 0
