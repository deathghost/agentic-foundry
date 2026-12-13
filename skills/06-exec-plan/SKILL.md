---
name: exec-plan
description: Step 6 — Execute implementation plan task-by-task inside an isolated git worktree using strict TDD, language rules, and model tier routing.
model: claude-sonnet-5-5
---
# Step 06: Exec-Plan — Thực thi Kế hoạch

1. **Readiness Gate:** Xác minh cả 3 file (`specs`, `tech-designs`, `plans`) cho `<doc-id>` đều có `status: ready`.
2. **Chọn chế độ thực thi (Tối ưu Token & Context):**
   - Nếu plan có **>= 3 tasks** hoặc chạm nhiều tầng/ngôn ngữ -> chuyển sang **`skills/06b-subagent-driven-execution/SKILL.md`** để cô lập ngữ cảnh từng task qua fresh subagent.
   - Nếu plan gọn (1–2 tasks nhỏ trong cùng module) -> thực thi tuần tự ngay trong phiên này ở **Tier `balanced`**.
3. **Isolate Workspace:** Tạo/chuyển sang git worktree riêng cho feature; cấm code trực tiếp trên `main`/`master` nếu chưa được user đồng ý.
4. **Nạp Rules & Tra cứu tiết kiệm token:**
   - Dùng `agents/codebase-explorer.md` (**Tier `fast`**) nếu cần tìm vị trí file/symbol trong repo lớn.
   - Đọc `rules/_common/architecture-and-testing.md` và đúng file `rules/<lang>.md` tương ứng với file sắp sửa.
5. **TDD Loop:** Thực thi từng task: `RED (viết test fail) -> GREEN (code tối thiểu pass) -> REFACTOR (dọn sạch theo rules) -> commit`. Gắn comment/annotation `// BR-<ID>` hoặc `// ADR-<ID>` tại điểm thực thi chính.
