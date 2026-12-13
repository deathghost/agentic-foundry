---
name: verify-done
description: Step 9 — Iron Law verification gate requiring fresh test, lint, and build execution evidence before any completion claim.
model: claude-haiku-5-5
---
# Step 09: Verify-Done — Cổng Xác Minh Bằng Chứng

**IRON LAW: NO COMPLETION CLAIMS WITHOUT FRESH VERIFICATION EVIDENCE.**

1. Xác định đầy đủ lệnh kiểm tra của dự án (`test`, `lint`, `typecheck`, `build`, `trace-coverage.sh`).
2. Chạy trực tiếp các lệnh đó trong lượt hội thoại hiện tại (không dùng kết quả cũ hoặc suy đoán "should pass").
3. Đọc toàn bộ output và kiểm tra `exit code == 0`.
4. Nếu bất kỳ lệnh nào fail -> DỪNG, quay lại bước sửa lỗi và chạy lại từ đầu.
