---
name: to-plan
description: Step 5 — Merge ready spec and tech-design into bite-sized TDD vertical-slice tasks at docs/agentic-workflow/plans/<doc-id>.md.
model: claude-opus-5-5
---
# Step 05: To-Plan — Kế hoạch Implement TDD

1. **Precondition:** Cả `specs/<doc-id>.md` và `tech-designs/<doc-id>.md` phải tồn tại và có `status: ready`.
2. Chia kế hoạch theo **Vertical Slices** (cắt ngang DB -> Backend -> API -> UI -> Tests), ưu tiên task prefactor cấu trúc trước khi thêm hành vi mới.
3. Mỗi task chia thành các step 2–5 phút theo chu trình TDD (`write failing test -> verify fail -> minimal implementation -> verify pass -> commit`) và khai báo rõ `Owns: BR-..., ADR-...`.
4. Lưu tại `docs/agentic-workflow/plans/<doc-id>.md` (`status: draft`), chạy `./scripts/check-plan-ownership.sh`, và chờ user mark `status: ready`.
