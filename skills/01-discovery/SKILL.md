---
name: discovery
description: Step 1 — Refine PRD/Idea brief into User Stories, Business Rules, and raw Examples via Three Amigos (Product/Dev/Tester). No user-visible artifact written.
model: claude-opus-5-5
---
# Step 01: Discovery — Tinh chỉnh yêu cầu

1. **No content, no refinement:** Nếu user chưa cung cấp nội dung PRD/Idea brief, dừng lại và yêu cầu user dán nội dung. Tuyệt đối không tự bịa yêu cầu.
2. **Three Amigos (Read-only fresh context):** Phân tích brief dưới 3 góc nhìn:
   - **Product:** Giá trị nghiệp vụ, phạm vi (in-scope / out-of-scope), tiêu chí thành công.
   - **Developer:** Tính khả thi, phụ thuộc hệ thống, rủi ro kỹ thuật.
   - **Tester:** Edge cases, dữ liệu biên, luồng lỗi, mâu thuẫn nghiệp vụ.
3. **Output:** Danh sách User Stories + Business Rules nháp + Examples (`✅ Valid` / `❌ Invalid` / `❓ Open Question`).
4. **Hard Gate:** Cấm viết code hoặc chuyển sang `02-write-spec` cho tới khi user xác nhận xong phần tinh chỉnh.
