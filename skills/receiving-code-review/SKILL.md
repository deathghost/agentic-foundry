---
name: receiving-code-review
description: Verify reviewer findings against actual code and specs before applying changes; push back with technical evidence when a finding is invalid.
model: claude-sonnet-5-5
---
# Skill: Receiving Code Review

1. **Đọc & Xác minh trước khi sửa:** Mở đúng file và dòng được nêu trong finding; kiểm tra xem vấn đề có thực sự tồn tại trong ngữ cảnh spec/framework hiện tại không.
2. **Phản biện có cơ sở:** Nếu reviewer hiểu sai yêu cầu nghiệp vụ (`BR-ID`) hoặc đề xuất mẫu xung đột với kiến trúc repo, giải thích ngắn gọn kèm dẫn chứng thay vì sửa mù quáng.
3. **Thứ tự ưu tiên:** Sửa toàn bộ `Critical` trước -> `Important` -> `Minor`, chạy test/linter sau mỗi cụm sửa đổi.
