#!/usr/bin/env bash
# Kiểm tra config golangci-lint của dự án Go có thực sự áp dụng được rule của plugin không.
# Các lỗi dưới đây đều không làm `golangci-lint run` báo lỗi: rule chỉ âm thầm mất tác dụng.
#   1. Còn module path giả của config mẫu (README §3: "Dự án Go: thay module path").
#   2. pkg của depguard dùng biến khác $gostd (vd. $all): depguard chỉ hiểu $gostd trong pkg, nên rule không khớp gói nào.
#   3. Khóa v1 linters-settings trong config v2: golangci-lint v2 bỏ qua cả khối.
#   4. golangci-lint config verify báo lỗi schema (chỉ chạy khi đã cài golangci-lint).
# Exit 0 khi đạt hoặc không phải dự án Go, 1 khi có lỗi.
set -euo pipefail

PLACEHOLDER="example.com/your-module"

if [[ ! -f go.mod ]]; then
  echo "OK: Không có go.mod ở thư mục hiện tại - bỏ qua kiểm tra config golangci-lint"
  exit 0
fi

# Cùng thứ tự tìm config với scripts/hooks/auto-lint-file: root dự án trước, rồi linters/.
CONFIG=""
for candidate in .golangci.yml .golangci.yaml linters/.golangci.yml; do
  if [[ -f "$candidate" ]]; then CONFIG="$candidate"; break; fi
done
if [[ -z "$CONFIG" ]]; then
  echo "WARN: Dự án Go nhưng không thấy .golangci.yml ở root hay trong linters/ - bỏ qua" >&2
  exit 0
fi

ERRORS=0
fail() { echo "ERROR: $CONFIG: $1" >&2; ERRORS=1; }

# `|| true`: grep thoát mã 1 khi không khớp; với set -e + pipefail script sẽ dừng im lặng.
HITS=$({ grep -nF "$PLACEHOLDER" "$CONFIG" || true; })
if [[ -n "$HITS" ]]; then
  MOD=$(go list -m 2>/dev/null | head -n1 || true)
  fail "còn module path giả '$PLACEHOLDER' (rule depguard không khớp gói nào). Thay bằng module path trong go.mod${MOD:+ ($MOD)} theo README §3:"
  printf '%s\n' "$HITS" | sed 's/^/    /' >&2
fi

HITS=$({ grep -nE "pkg:[[:space:]]*[\"']?\\$" "$CONFIG" | grep -vE "pkg:[[:space:]]*[\"']?\\\$gostd([\"'[:space:]]|$)" || true; })
if [[ -n "$HITS" ]]; then
  fail "pkg của depguard dùng biến không được hỗ trợ (chỉ có \$gostd; \$all/\$test chỉ dùng cho files):"
  printf '%s\n' "$HITS" | sed 's/^/    /' >&2
fi

if grep -qE '^version:[[:space:]]*["'"'"']?2' "$CONFIG" && grep -qE '^linters-settings:' "$CONFIG"; then
  fail "config version 2 nhưng dùng khóa v1 'linters-settings:' - golangci-lint v2 bỏ qua cả khối; chuyển thành 'linters.settings:'"
fi

if command -v golangci-lint >/dev/null 2>&1; then
  if ! VERIFY=$(golangci-lint config verify --config "$CONFIG" 2>&1); then
    fail "golangci-lint config verify báo lỗi:"
    printf '%s\n' "$VERIFY" | sed 's/^/    /' >&2
  fi
else
  echo "WARN: Chưa cài golangci-lint - bỏ qua 'golangci-lint config verify'" >&2
fi

if [[ "$ERRORS" -ne 0 ]]; then exit 1; fi
echo "OK: $CONFIG hợp lệ và không còn module path giả"
exit 0
