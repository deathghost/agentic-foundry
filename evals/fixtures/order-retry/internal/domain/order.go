package domain

// Order là đơn hàng có thể cần retry thanh toán.
type Order struct {
	ID         string
	RetryCount int
}
