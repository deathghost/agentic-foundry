#!/usr/bin/env bash
# Kiểm tra traceability cho <doc-id>:
#   - Mỗi BR-ID trong specs/<doc-id>.md có >= 1 trace trong code sản phẩm (PROD) và >= 1 trong test (TEST).
#   - Mỗi ADR-ID trong tech-designs/<doc-id>.md có >= 1 trace trong code sản phẩm (PROD).
# Exit 0 khi đủ trace, 1 khi thiếu trace hoặc thiếu spec.
set -euo pipefail

DOC_ID="${1:-}"
if [[ -z "$DOC_ID" ]]; then
  echo "Usage: $0 <doc-id>" >&2
  exit 1
fi

SPEC_FILE="docs/agentic-workflow/specs/${DOC_ID}.md"
if [[ ! -f "$SPEC_FILE" ]]; then
  echo "ERROR: Không tìm thấy spec file: $SPEC_FILE" >&2
  exit 1
fi

BR_IDS=$(grep -oE 'BR-[A-Z0-9_-]*[0-9]' "$SPEC_FILE" | sort -u || true)

# BR-ID và ADR-ID phải kết thúc bằng chữ số để không bắt nhầm chữ "ADR-ID" trong văn bản.
# KHÔNG ghi ADR-ID/BR-ID cụ thể trong comment của script: script nằm trong repo nên sẽ bị đếm như một trace giả.
DESIGN_FILE="docs/agentic-workflow/tech-designs/${DOC_ID}.md"
ADR_IDS=""
if [[ -f "$DESIGN_FILE" ]]; then
  ADR_IDS=$(grep -oE 'ADR-[A-Z0-9_-]*[0-9]' "$DESIGN_FILE" | sort -u || true)
else
  echo "WARN: Không tìm thấy tech-design: $DESIGN_FILE - bỏ qua kiểm tra ADR-ID" >&2
fi

if [[ -z "$BR_IDS" && -z "$ADR_IDS" ]]; then
  echo "OK: Không có BR-ID/ADR-ID nào cần trace cho $DOC_ID"
  exit 0
fi

# .agentic/ chứa sổ và báo cáo của workflow (gói diff, review có ghi BR/ADR-ID): đếm chúng là trace thì gate xanh giả.
PROD_EXCLUDES=(--exclude-dir=docs --exclude-dir=.git --exclude-dir=.agentic --exclude="*_test.go" --exclude="*.spec.*" --exclude="*.test.*" --exclude="*Test.java")
TEST_INCLUDES=(--exclude-dir=.agentic --include="*_test.go" --include="*.spec.*" --include="*.test.*" --include="*Test.java" --include="*.feature")

MISSING=0
for br in $BR_IDS; do
  # `|| true`: grep thoát mã 1 khi không có kết quả; với pipefail + set -e, script sẽ dừng im lặng
  # ngay tại BR đầu tiên thiếu trace mà không in CRITICAL GAP và không xét các BR còn lại.
  PROD_HITS=$({ grep -rn "$br" "${PROD_EXCLUDES[@]}" . 2>/dev/null || true; } | wc -l | tr -d ' ')
  TEST_HITS=$({ grep -rn "$br" "${TEST_INCLUDES[@]}" . 2>/dev/null || true; } | wc -l | tr -d ' ')
  if [[ "$PROD_HITS" -lt 1 || "$TEST_HITS" -lt 1 ]]; then
    echo "CRITICAL GAP: $br thiếu trace (PROD=$PROD_HITS, TEST=$TEST_HITS)" >&2
    MISSING=1
  fi
done

for adr in $ADR_IDS; do
  # Khớp có ranh giới: một ADR-ID không được khớp vào ID dài hơn có cùng tiền tố (vd. số 1 trong số 10).
  PROD_HITS=$({ grep -rnE "${adr}([^A-Za-z0-9_-]|\$)" "${PROD_EXCLUDES[@]}" . 2>/dev/null || true; } | wc -l | tr -d ' ')
  if [[ "$PROD_HITS" -lt 1 ]]; then
    echo "CRITICAL GAP: $adr thiếu code trace (PROD=$PROD_HITS)" >&2
    MISSING=1
  fi
done

exit "$MISSING"
