---
name: receiving-code-review
description: >-
  Nhận và xử lý feedback review (từ 08, task reviewer 06b, reviewer người hoặc bình luận MR/PR): kiểm chứng từng finding
  với code và spec trước khi sửa, hỏi lại khi chưa rõ, phản biện bằng bằng chứng khi finding sai, sửa theo thứ tự mức độ.
  Dùng khi: vừa nhận danh sách finding, bình luận PR/MR, hoặc đề xuất sửa từ reviewer.
  Trigger: "xử lý review", "sửa theo review", "reviewer nói", "comment trên PR", "feedback review", "fix findings".
  KHÔNG dùng khi: tự review code (→ 08), chưa có feedback nào.
model: claude-sonnet-5-5
---
# Skill: Receiving Code Review

Feedback review là đề xuất cần đánh giá, không phải mệnh lệnh cần làm theo. Kiểm chứng trước, sửa sau.

## 1. Đọc hết trước khi sửa
Đọc toàn bộ danh sách finding. Có mục chưa hiểu → **hỏi lại TRƯỚC khi sửa bất kỳ mục nào**: các mục thường liên quan nhau, sửa một phần dựa trên cách hiểu sai sẽ phải làm lại.

## 2. Kiểm chứng từng finding
1. Mở đúng file và dòng được nêu; xác nhận vấn đề có thật trong code hiện tại.
2. Đối chiếu với spec (BR), tech-design (ADR), plan (Global Constraints) và `rules/<lang>.md`.
3. Phân loại:
   - **Đúng** → sửa.
   - **Sai** (reviewer hiểu nhầm BR, code đã xử lý ở chỗ khác, đề xuất phá chức năng) → phản biện ngắn gọn kèm bằng chứng: `file:dòng`, BR-ID, output test.
   - **YAGNI** (đề xuất thêm tính năng/trừu tượng mà spec không yêu cầu) → `grep` xem có nơi dùng; không có → đề xuất bỏ và nói rõ lý do.
   - **Mâu thuẫn với plan/spec đã ready** → không tự quyết: trình cho user (nêu finding, đoạn plan/spec liên quan, phương án). Đổi hành vi nghiệp vụ thì đi lại từ `01`/`02`.
   - **Không kiểm chứng được** → nói rõ "chưa kiểm chứng được vì …", không đoán.

## 3. Sửa theo thứ tự
Critical → Important → Minor (Minor do user quyết). Mỗi lần sửa:
- Có test tái hiện vấn đề (fail trước khi sửa) khi finding là lỗi hành vi.
- Chạy test + lint của phần bị ảnh hưởng sau mỗi cụm sửa.
- Không sửa thêm ngoài phạm vi finding.

## 4. Phản hồi
- Không nói lời đồng ý xã giao ("Bạn hoàn toàn đúng!", "Góp ý tuyệt vời!", "Cảm ơn đã chỉ ra"). Nêu việc đã làm: "Đã sửa: <gì> tại `file:dòng`, test `<lệnh>` pass."
- Đã phản biện mà hóa ra mình sai → nói thẳng "Đã kiểm lại, bạn đúng: <lý do>. Đã sửa." Không xin lỗi dài dòng.
- Trả lời bình luận trên PR/MR ngay trong thread của bình luận đó.
- Báo cáo cuối: bảng `Finding | Kết quả (đã sửa / phản biện / chờ user) | Bằng chứng`.

Sửa xong Critical/Important → re-review (`08-exec-review`, BASE = HEAD lượt review trước). Code sửa đi theo 06/06b (TDD, commit). Re-review sạch → `09-verify-done` trên HEAD mới. Feedback đến từ PR/MR đang mở → chỉ khi 09 đạt mới quay lại `10-ship` để push và cập nhật bằng chứng; không push thẳng sau khi sửa.
