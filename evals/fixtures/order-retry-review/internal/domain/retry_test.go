package domain

import (
	"testing"
	"time"
)

// BR-ORDER-RETRY-02
func TestNextRetryFirstAttempt(t *testing.T) {
	delay, ok := NextRetry(1)
	if !ok || delay != time.Second {
		t.Fatalf("NextRetry(1) = %v, %v; want 1s, true", delay, ok)
	}
}
