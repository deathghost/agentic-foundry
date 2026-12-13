---
name: subagent-driven-execution
description: Step 6B — Execute multi-task plans by dispatching a fresh context subagent per task with two-stage per-task review (Spec compliance then Code quality) and tiered models.
model: claude-sonnet-5-5
---
# Step 06B: Subagent-Driven Execution (Fresh Context per Task)

Mục tiêu: Giữ context window của Orchestrator luôn nhỏ gọn (< 40K tokens) bằng cách giao **mỗi task trong plan cho một subagent độc lập**, kết hợp phân tầng model theo `model-tiers.yaml`.

## Phân bổ Model Tier trong vòng lặp
- **Orchestrator (bạn):** `balanced` — Chỉ đọc mục lục plan, theo dõi trạng thái task (`pending -> in_progress -> completed`), truyền đúng ngữ cảnh tối thiểu cho từng subagent. KHÔNG tự viết toàn bộ code vào context chính.
- **Explorer Subagent (`agents/codebase-explorer.md`):** `fast` — Tra cứu nhanh file/interface liên quan trước khi implement nếu plan chưa chỉ rõ đường dẫn.
- **Implementer Subagent:** `balanced` — Thực thi trọn vẹn 1 task theo TDD (RED -> GREEN -> REFACTOR -> commit).
- **Task Spec Reviewer (`agents/spec-auditor.md`):** `frontier` — Kiểm tra nhanh diff của task vừa xong có khớp `BR-ID`/`ADR-ID` và yêu cầu của task không (chống làm thừa hoặc làm thiếu).
- **Task Quality Reviewer (`agents/<lang>-reviewer.md`):** `balanced` — Kiểm tra nhanh chuẩn ngôn ngữ, test quality và linter cho diff của task đó.

## Quy trình thực thi từng Task (Lặp cho Task 1..N)

1. **Chuẩn bị (Readiness & Worktree):**
   - Đảm bảo 3 tài liệu (`specs`, `tech-designs`, `plans`) của `<doc-id>` đều `status: ready` và đang ở trong git worktree riêng.
   - Đọc toàn bộ `docs/agentic-workflow/plans/<doc-id>.md` một lần, trích xuất danh sách Task và thông tin `Architecture / Global Constraints`.
2. **Dispatch Implementer Subagent (Fresh Context · Tier `balanced`):**
   - Truyền vào prompt của Implementer:
     * Nội dung đầy đủ của **duy nhất Task N** (kèm `Owns: BR-..., ADR-...`).
     * Tóm tắt `Global Constraints` từ plan.
     * Đường dẫn bắt buộc phải đọc: `rules/_common/architecture-and-testing.md` + `rules/<lang>.md` tương ứng.
   - Yêu cầu Implementer: làm đúng scope Task N, viết test fail trước, code tối thiểu pass, chạy `./scripts/hooks/auto-lint-file.sh`, commit vào worktree và báo cáo tóm tắt (files changed, test output, câu hỏi/vướng mắc nếu có).
   - Nếu Implementer hỏi lại -> trả lời rõ ràng và dispatch tiếp; tuyệt đối không để subagent tự đoán.
3. **Two-Stage Per-Task Review (Chạy tuần tự trước khi qua Task N+1):**
   - **Stage 3a — Spec Compliance (`frontier`):** Kiểm tra code của Task N có thỏa mãn đúng `Owns: BR-...` và tiêu chí chấp nhận của Task N không. Nếu thiếu hoặc làm thừa ngoài scope -> gọi Implementer sửa ngay và re-check Stage 3a.
   - **Stage 3b — Code Quality & Language Rules (`balanced`):** Kiểm tra convention ngôn ngữ, modularity, test quality. Nếu có lỗi `Critical`/`Important` -> gọi Implementer sửa và re-check Stage 3b.
4. **Chốt Task & Chuyển tiếp:**
   - Đánh dấu Task N là `completed` trong tracker, giải phóng context chi tiết của Task N, chuyển sang Task N+1.
5. **Hoàn tất toàn bộ Plan:**
   - Sau khi tất cả Task `1..N` đều pass Stage 3a & 3b -> chuyển sang **`skills/07-gen-steps/SKILL.md`** (nếu có `.feature`) hoặc **`skills/08-exec-review/SKILL.md`** (review tổng thể toàn bộ diff).
