// Package domain chứa quy tắc nghiệp vụ của đơn hàng.
package domain

import "time"

// MaxRetries giới hạn số lần retry. BR-ORDER-RETRY-01
const MaxRetries = 3

// NextRetry trả về khoảng chờ trước lần retry thứ attempt (bắt đầu từ 1). BR-ORDER-RETRY-02, ADR-ORDER-RETRY-01
func NextRetry(attempt int) (time.Duration, bool) {
	if attempt < 1 || attempt > MaxRetries {
		return 0, false
	}
	return time.Second << (attempt - 1), true
}
