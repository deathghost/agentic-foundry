---
paths: ["**/*.go", "go.mod", "go.sum"]
---
# Golang Architecture, Patterns & Conventions

## 1. Architecture & Design Patterns
- **Layered Separation:** `cmd/` -> `internal/transport` (HTTP/gRPC) -> `internal/service` (use-case) -> `internal/repository` (DB/external), cùng `internal/domain` độc lập. Cấm import ngược từ `service` lên `transport`, hoặc từ `domain` ra hạ tầng.
- **Interface Design:** *"Accept interfaces, return structs"*. Khai báo interface nhỏ (1–3 methods) tại package tiêu thụ (**consumer**), trả về concrete struct.
- **Concurrency & Resilience:** Truyền `context.Context` làm tham số đầu tiên cho mọi hàm I/O. Dùng `errgroup.WithContext` cho fan-out goroutines; mọi goroutine phải có điều kiện dừng rõ ràng (tránh goroutine leak). Áp dụng timeout, retry có jitter và circuit breaker khi gọi external HTTP/gRPC.

## 2. Conventions & Best Practices
- Wrap error bằng `fmt.Errorf("action %s: %w", id, err)` và kiểm tra bằng `errors.Is` / `errors.As`.
- Dùng **Functional Options** (`type Option func(*Client)`) cho struct có > 3 tham số cấu hình tùy chọn.
- Dùng Table-Driven Tests (`tests := []struct{ name string; ... }`) cho unit test.

## 3. Anti-patterns Cấm
- Dùng `panic` cho lỗi nghiệp vụ hoặc request lỗi.
- Bỏ qua lỗi trả về (`_ = fn()`) khi chưa xử lý hoặc chưa có lý do tường minh.
- Khởi tạo `context.Background()` giữa luồng xử lý request.
