---
paths: ["**/*.sql", "**/migrations/**"]
---
# SQL & Database Migration Architecture, Patterns & Conventions

## 1. Architecture & Design Patterns
- **Expand & Contract (Zero-Downtime Migrations):** Thay đổi schema an toàn qua nhiều bước: (1) thêm cột nullable/default không khóa bảng + dual-write -> (2) backfill theo batch -> (3) chuyển code đọc cột mới -> (4) xóa cột cũ ở bản phát hành sau.
- **Relational Integrity & Indexing:** Khai báo rõ Primary Key, Foreign Key, `NOT NULL`, `UNIQUE`, `CHECK`; tạo index cho mọi Foreign Key và cột lọc/nối tần suất cao (`idx_<table>_<cols>`).
- **Pagination:** Dùng Keyset / Cursor pagination thay vì `OFFSET` lớn.

## 2. Conventions & Best Practices
- Dùng `snake_case` cho tên bảng, cột, index; viết hoa từ khóa SQL (`SELECT`, `FROM`, `WHERE`, `JOIN`, `GROUP BY`, `ORDER BY`).
- Luôn dùng Parameterized Queries ở tầng ứng dụng.
- Kiểm tra `EXPLAIN ANALYZE` cho truy vấn phức tạp hoặc bảng lớn.

## 3. Anti-patterns Cấm
- Dùng `SELECT *` trong truy vấn production.
- Chạy `UPDATE` hoặc `DELETE` không có mệnh đề `WHERE`.
- Chạy `ALTER TABLE` gây lock bảng lớn đồng bộ trong giờ cao điểm.
