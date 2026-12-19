package domain

import "time"

// MaxRetries giới hạn số lần retry. BR-ORDER-RETRY-01
const MaxRetries = 5

// NextRetry trả về khoảng chờ trước lần retry thứ attempt (bắt đầu từ 1). BR-ORDER-RETRY-02
func NextRetry(attempt int) (time.Duration, bool) {
	if attempt > MaxRetries {
		return 0, false
	}
	return time.Duration(attempt) * time.Second, true
}
