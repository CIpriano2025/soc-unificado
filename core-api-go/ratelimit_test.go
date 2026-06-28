package main

import (
	"net/http"
	"net/http/httptest"
	"sync"
	"testing"
	"time"
)

func TestRateLimiterAllows(t *testing.T) {
	rl := newRateLimiter(5, time.Second)
	for i := 0; i < 5; i++ {
		if !rl.allow("10.0.0.1") {
			t.Fatalf("request %d should be allowed", i+1)
		}
	}
}

func TestRateLimiterBlocks(t *testing.T) {
	rl := newRateLimiter(3, time.Second)
	for i := 0; i < 3; i++ {
		rl.allow("10.0.0.2")
	}
	if rl.allow("10.0.0.2") {
		t.Fatal("4th request should be blocked")
	}
}

func TestRateLimiterDifferentIPs(t *testing.T) {
	rl := newRateLimiter(2, time.Second)
	rl.allow("10.0.0.1")
	rl.allow("10.0.0.1")
	if !rl.allow("10.0.0.2") {
		t.Fatal("request from different IP should be allowed (separate counter)")
	}
}

func TestRateLimiterResets(t *testing.T) {
	rl := newRateLimiter(2, 50*time.Millisecond)
	rl.allow("10.0.0.3")
	rl.allow("10.0.0.3")
	if rl.allow("10.0.0.3") {
		t.Fatal("should be blocked before window expires")
	}
	time.Sleep(60 * time.Millisecond)
	if !rl.allow("10.0.0.3") {
		t.Fatal("should be allowed after window expires")
	}
}

func TestRateLimiterCleanup(t *testing.T) {
	rl := newRateLimiter(1, 10*time.Millisecond)
	rl.allow("10.0.0.4")
	time.Sleep(30 * time.Millisecond)
	rl.mu.Lock()
	_, exists := rl.visitors["10.0.0.4"]
	rl.mu.Unlock()
	if exists {
		t.Fatal("stale visitor should have been cleaned up after window expires")
	}
}

func TestRateLimitMiddleware(t *testing.T) {
	rl := newRateLimiter(2, time.Second)
	handler := rateLimitMiddleware(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.WriteHeader(http.StatusOK)
	}), rl)

	// First 2 requests should pass
	for i := 0; i < 2; i++ {
		req := httptest.NewRequest("GET", "/", nil)
		rec := httptest.NewRecorder()
		handler.ServeHTTP(rec, req)
		if rec.Code != http.StatusOK {
			t.Fatalf("request %d should be 200, got %d", i+1, rec.Code)
		}
	}

	// 3rd request from same IP should be 429
	req := httptest.NewRequest("GET", "/", nil)
	rec := httptest.NewRecorder()
	handler.ServeHTTP(rec, req)
	if rec.Code != http.StatusTooManyRequests {
		t.Fatalf("should be 429, got %d", rec.Code)
	}
}

func TestRateLimiterConcurrent(t *testing.T) {
	rl := newRateLimiter(100, time.Second)
	var wg sync.WaitGroup
	for i := 0; i < 50; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			for j := 0; j < 5; j++ {
				rl.allow("10.0.0.5")
			}
		}()
	}
	wg.Wait()
	// After 250 calls with a limit of 100, many should be blocked
	if rl.allow("10.0.0.5") {
		t.Fatal("should be blocked after 100 requests")
	}
}
