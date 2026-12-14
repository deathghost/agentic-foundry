---
name: to-plan
description: >-
  Bước 05 — lập implementation plan tại docs/agentic-workflow/plans/<doc-id>.md từ spec + tech-design đã ready:
  task theo vertical slice, mỗi task có Owns (BR/ADR), Files, Interfaces và các bước TDD 2–5 phút kèm code, lệnh và
  kết quả mong đợi; Global Constraints chép nguyên văn từ spec. Dùng khi: spec và tech-design đều ready, trước khi
  chạm code. Trigger: "lập plan", "viết plan", "implementation plan", "chia task", "plan từ spec".
  KHÔNG dùng khi: spec hoặc tech-design chưa ready (→ 02/04), đang thực thi plan (→ 06/06b).
model: claude-opus-5-5
---
# Step 05: To-Plan — Kế hoạch Implement TDD

Người đọc plan là implementer **không có ngữ cảnh** của dự án và chỉ thấy đúng task của mình. Plan phải đủ để làm mà không cần đoán.

## 0. Precondition
`specs/<doc-id>.md` và `tech-designs/<doc-id>.md` đều tồn tại và `status: ready`. Thiếu/draft → DỪNG, chỉ về `02-write-spec` / `04-write-technical-design`.

## 1. Phạm vi & cấu trúc file
- Spec gồm nhiều subsystem độc lập → đề xuất tách plan, mỗi plan tự tạo ra phần mềm chạy và test được.
- Trước khi chia task, liệt kê file sẽ tạo/sửa và trách nhiệm từng file (từ Implementation Map của tech-design; khám thêm bằng `agents/codebase-explorer.md` khi cần). Theo đúng cách chia file và pattern repo đang dùng.

## 2. Chia task
- **Vertical slice:** mỗi task cắt dọc qua các tầng cần thiết (DB → domain → API → UI → test) và tự chứng minh được bằng test. Không chia theo tầng ngang ("làm hết DB", "làm hết API").
- Task prefactor (dọn cấu trúc, không đổi hành vi) đứng trước task thêm hành vi.
- **Cỡ task:** một implementer làm xong trong một phiên; chạm hơn 5–6 file hoặc nhiều quyết định → tách.
- Task có giao diện: tiêu đề `### Task N: [UI] …` và trỏ tới màn hình trong mục UI của tech-design.
- **Owns:** mỗi BR (spec §3) và mỗi ADR (tech-design) thuộc ĐÚNG MỘT task. NFR đưa vào Global Constraints.

## 3. Viết plan theo `references/plan-template.md`
- **Header:** Goal, Architecture, Tech Stack, **Global Constraints** — ràng buộc toàn dự án chép **nguyên văn** từ spec/tech-design (giá trị chính xác, định dạng, NFR, version), mỗi dòng một ý. Mọi task ngầm bao gồm mục này; implementer và reviewer nhận nó ở mọi task.
- **Mỗi task:** `**Owns:**`, `**Files:**` (Create/Modify/Test, đường dẫn chính xác, có khoảng dòng khi sửa), `**Interfaces:**` (Consumes/Produces — chữ ký chính xác task khác dựa vào), rồi các bước checkbox:
  1. Viết test fail (có code test).
  2. Chạy test, xác nhận FAIL (lệnh + lỗi mong đợi).
  3. Code tối thiểu (có code).
  4. Chạy test, xác nhận PASS (lệnh).
  5. Commit (lệnh git).
- **Không để chỗ trống** — những thứ sau là lỗi plan:
  - "TBD", "TODO", "làm sau", "bổ sung chi tiết";
  - "xử lý lỗi phù hợp", "thêm validation", "xử lý edge case";
  - "viết test cho phần trên" mà không có code test;
  - "tương tự Task N" — lặp lại nội dung, vì implementer có thể đọc các task không theo thứ tự;
  - bước mô tả việc cần làm mà không có code/lệnh;
  - nhắc tới hàm/type không được định nghĩa ở task nào.

## 4. Tự rà
1. **Phủ spec:** chỉ ra được task hiện thực từng BR/NFR; thiếu → thêm task.
2. **Chỗ trống:** quét theo danh sách ở mục 3.
3. **Nhất quán kiểu:** tên hàm, chữ ký, field dùng ở task sau khớp với task trước (`clearLayers()` ở Task 3 nhưng `clearFullLayers()` ở Task 7 là lỗi).
4. **UI:** mỗi task `[UI]` trỏ tới màn hình có trong tech-design; thiếu → quay lại 04 bổ sung.
5. **Gate sở hữu** ở root dự án: `bash scripts/check-plan-ownership.sh <doc-id>` (Windows: `scripts/check-plan-ownership.ps1 -DocId <doc-id>`). Exit 0 là đạt. Script báo task thiếu dòng Owns, BR/ADR chưa ai sở hữu, bị sở hữu hai lần, hoặc ID treo — sửa rồi chạy lại.

## 5. Review bằng subagent mới (trước Ready)
Tự rà là tác giả tự chấm bài. Dispatch 1 subagent read-only (tier `frontier`) với prompt `references/plan-reviewer-prompt.md`, truyền đường dẫn plan, spec, tech-design. Kết quả `Approved` hoặc `Issues Found`: sửa mọi Issue; sửa nhiều → review lại. Recommendation chỉ mang tính gợi ý. Chỉ bỏ bước này với plan 1 task tầm thường.

## 6. Ready & bàn giao
Trình plan; chỉ user được đổi `status: ready` (cùng quy tắc với 02). Sau đó đưa lựa chọn thực thi:
- 1–2 task gọn trong một module → `06-exec-plan`.
- Từ 3 task, hoặc chạm nhiều tầng/ngôn ngữ → `06b-subagent-driven-execution` (`/subagent-exec <doc-id>`).
