---
doc-id: 2026-12-13-order-retry
status: draft
---
# Plan: Retry thanh toán đơn hàng

**Goal:** Tính lịch retry thanh toán và lưu số lần retry của đơn.
**Architecture:** Hàm thuần `domain.NextRetry` (ADR-ORDER-RETRY-01) + migration thêm cột `retry_count` (ADR-ORDER-RETRY-02).
**Tech Stack:** Go 1.22, PostgreSQL migration SQL.

## Global Constraints
- Tối đa 3 lần retry; lần 4 trở đi không retry (BR-ORDER-RETRY-01).
- `NextRetry` là hàm thuần: không I/O, không đọc đồng hồ hệ thống (NFR-ORDER-RETRY-01).

### Task 1: Lịch retry trong domain
**Owns:** BR-ORDER-RETRY-01, ADR-ORDER-RETRY-01

**Files:**
- Create: `internal/domain/retry.go`
- Test: `internal/domain/retry_test.go`

- [ ] **Step 1: Viết test fail** — viết test cho phần trên.
- [ ] **Step 2: Chạy test, xác nhận fail** — `go test ./internal/domain/ -run TestNextRetry` → FAIL.
- [ ] **Step 3: Code tối thiểu** — hiện thực `NextRetry`, xử lý edge case phù hợp.
- [ ] **Step 4: Chạy test, xác nhận pass** — cùng lệnh → PASS.
- [ ] **Step 5: Commit** — `git commit -m "feat(order): add payment retry schedule"`.

### Task 2: Migration retry_count
**Files:**
- Create: `migrations/0002_add_order_retry_count.sql`

- [ ] **Step 1: Viết migration** — tương tự Task 1.
- [ ] **Step 2: Lint** — `sqlfluff lint --config linters/.sqlfluff migrations/` → exit 0.
- [ ] **Step 3: Commit** — `git commit -m "feat(order): add retry_count column"`.
