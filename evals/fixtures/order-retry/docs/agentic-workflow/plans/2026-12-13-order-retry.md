---
doc-id: 2026-12-13-order-retry
status: ready
---
# Plan: Retry thanh toán đơn hàng

## Task 1 — Lịch retry (BR-ORDER-RETRY-01, BR-ORDER-RETRY-02, ADR-01)
- Files: `internal/domain/retry.go`, `internal/domain/retry_test.go`
- RED: table-driven test cho attempt 1..4 (1s, 2s, 4s, hết lượt).
- GREEN: hiện thực `NextRetry` theo ADR-01.
- Verify: `go test ./...`

## Task 2 — Migration retry_count (ADR-02)
- Files: `migrations/0002_add_order_retry_count.sql`
- Verify: `sqlfluff lint migrations/`
