---
doc-id: 2026-12-13-order-retry
status: ready
---
# Plan: Retry thanh toán đơn hàng

**Goal:** Tính lịch retry thanh toán và lưu số lần retry của đơn.
**Architecture:** Hàm thuần `domain.NextRetry` (ADR-ORDER-RETRY-01) + migration thêm cột `retry_count` (ADR-ORDER-RETRY-02).
**Tech Stack:** Go 1.22, PostgreSQL migration SQL.

## Global Constraints
- Tối đa 3 lần retry; lần 4 trở đi không retry (BR-ORDER-RETRY-01).
- Delay = `1s << (attempt-1)`: 1s, 2s, 4s (BR-ORDER-RETRY-02).
- `NextRetry` là hàm thuần: không I/O, không đọc đồng hồ hệ thống (NFR-ORDER-RETRY-01).
- Migration không backfill bằng `UPDATE` toàn bảng.

### Task 1: Lịch retry trong domain
**Owns:** BR-ORDER-RETRY-01, BR-ORDER-RETRY-02, ADR-ORDER-RETRY-01

**Files:**
- Create: `internal/domain/retry.go`
- Test: `internal/domain/retry_test.go`

**Interfaces:**
- Consumes: không có.
- Produces: `func NextRetry(attempt int) (time.Duration, bool)`, hằng `MaxRetries = 3`.

- [ ] **Step 1: Viết test fail** — table-driven cho attempt 1..4: `(1s,true)`, `(2s,true)`, `(4s,true)`, `(0,false)`.
- [ ] **Step 2: Chạy test, xác nhận fail** — `go test ./internal/domain/ -run TestNextRetry` → FAIL (`NextRetry` chưa định nghĩa).
- [ ] **Step 3: Code tối thiểu** — `if attempt > MaxRetries { return 0, false }; return time.Second << (attempt-1), true`.
- [ ] **Step 4: Chạy test, xác nhận pass** — cùng lệnh → PASS.
- [ ] **Step 5: Commit** — `git commit -m "feat(order): add payment retry schedule"`.

### Task 2: Migration retry_count
**Owns:** ADR-ORDER-RETRY-02

**Files:**
- Create: `migrations/0002_add_order_retry_count.sql`

**Interfaces:**
- Consumes: bảng `orders` hiện có.
- Produces: cột `orders.retry_count INT NOT NULL DEFAULT 0`.

- [ ] **Step 1: Viết migration** — `ALTER TABLE orders ADD COLUMN retry_count INT NOT NULL DEFAULT 0;`
- [ ] **Step 2: Lint** — `sqlfluff lint --config linters/.sqlfluff migrations/` → exit 0.
- [ ] **Step 3: Commit** — `git commit -m "feat(order): add retry_count column"`.
