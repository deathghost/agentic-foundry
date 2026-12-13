package domain

import (
	"testing"
	"time"
)

// BR-ORDER-RETRY-01, BR-ORDER-RETRY-02
func TestNextRetry(t *testing.T) {
	tests := []struct {
		name      string
		attempt   int
		wantDelay time.Duration
		wantOK    bool
	}{
		{name: "lần 1 chờ 1s", attempt: 1, wantDelay: time.Second, wantOK: true},
		{name: "lần 2 chờ 2s", attempt: 2, wantDelay: 2 * time.Second, wantOK: true},
		{name: "lần 3 chờ 4s", attempt: 3, wantDelay: 4 * time.Second, wantOK: true},
		{name: "lần 4 hết lượt", attempt: 4, wantDelay: 0, wantOK: false},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			delay, ok := NextRetry(tt.attempt)
			if delay != tt.wantDelay || ok != tt.wantOK {
				t.Fatalf("NextRetry(%d) = %v, %v; want %v, %v", tt.attempt, delay, ok, tt.wantDelay, tt.wantOK)
			}
		})
	}
}
