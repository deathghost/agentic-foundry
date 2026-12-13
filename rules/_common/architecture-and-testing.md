---
paths: ["**/*"]
---
# Common Architecture & Testing Standards

## 1. Architecture & Module Design
- **Deep Modules over Shallow Modules:** Thiết kế module/service có giao diện đơn giản, che giấu tốt độ phức tạp bên trong. Tránh tạo các lớp wrapper trung gian chỉ chuyển tiếp tham số.
- **Dependency Rule:** Phụ thuộc luôn hướng từ ngoài (Transport/UI/Infrastructure) vào trong (Domain/Business Rules). Domain không phụ thuộc framework hay driver I/O cụ thể.
- **Boundary Validation:** Mọi dữ liệu vào từ biên ngoài (HTTP request, event, file, env, DB) phải được validate tại boundary trước khi đi vào domain.

## 2. Testing Standards (Chống False-Green)
- **Traceability:** Mỗi Business Rule (`BR-<ID>`) phải có ít nhất 1 annotation/comment tham chiếu trong code sản phẩm và 1 trong test.
- **Minimal Mocking:** Không mock các collaborator nội bộ thuần logic; chỉ stub/mock biên ngoài (external API, message broker, clock/random).
- **Zero Flaky / Cheating:** Cấm `skip` / `only` trong commit; mọi test phải có assertion cụ thể kiểm tra cả happy path, boundary cases và error path.
