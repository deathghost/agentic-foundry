---
name: write-spec
description: Step 2 — Commit durable engineering spec at docs/agentic-workflow/specs/<doc-id>.md with BR-ID and NFR-ID.
model: claude-opus-5-5
---
# Step 02: Write-Spec — Đặc tả kỹ thuật

1. Khởi tạo `<doc-id>` theo định dạng `yyyy-MM-dd-<feature-slug>`.
2. Tạo file `docs/agentic-workflow/specs/<doc-id>.md` với YAML frontmatter `doc-id`, `status: draft` (chỉ user mới được chuyển sang `ready`).
3. Gồm đủ 5 mục:
   - `1. Overview` (Tóm tắt, phạm vi, stakeholders)
   - `2. User Stories`
   - `3. Business Rules` (Mỗi rule gắn mã duy nhất `BR-<SLUG>-01` kèm ví dụ `✅`/`❌`)
   - `4. NFRs` (Hiệu năng, bảo mật, độ tin cậy gắn mã `NFR-01`)
   - `5. Open Questions` (Gán owner rõ ràng)
