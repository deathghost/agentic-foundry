---
doc-id: 2026-12-13-order-retry
status: ready
---
# Tech Design: Retry thanh toán đơn hàng

## ADR-ORDER-RETRY-01: Lịch retry là hàm thuần trong domain
- Đặt tại `internal/domain/retry.go`: `func NextRetry(attempt int) (time.Duration, bool)`.
- `attempt` bắt đầu từ 1. Trả về `(delay, true)` nếu còn được retry, `(0, false)` nếu hết lượt.
- Hằng `MaxRetries = 3`. Delay = `1s << (attempt-1)`.
- Thực thi BR-ORDER-RETRY-01, BR-ORDER-RETRY-02, NFR-ORDER-RETRY-01.

## ADR-ORDER-RETRY-02: Lưu số lần retry theo expand & contract
- Migration `migrations/0002_add_order_retry_count.sql`: `ALTER TABLE orders ADD COLUMN retry_count INT NOT NULL DEFAULT 0;`
- Không backfill bằng `UPDATE` toàn bảng (DEFAULT đã đủ).

## Data flow
PaymentService (ngoài phạm vi bản này) gọi `domain.NextRetry(order.RetryCount + 1)` sau mỗi lần trừ tiền thất bại.
