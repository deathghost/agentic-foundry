---
name: retro-to-lint
description: Convert recurring code review findings into deterministic linter rules or concise entries in rules/<language>.md.
model: claude-opus-5-5
---
# Skill: Retro-to-Lint — Chuyển Lỗi Review Thành Luật Cứng

1. Thu thập các finding mức `Critical` / `Important` lặp lại >= 2 lần trong quá trình review.
2. Phân loại:
   - **Bắt được bằng công cụ tĩnh:** Viết snippet rule cho `.golangci.yml` (`depguard`/`revive`), `eslint.config.mjs` (`no-restricted-syntax`), `stylelint.config.mjs`, `.sqlfluff`, hoặc `ArchUnit`.
   - **Quy ước thiết kế:** Bổ sung 1–2 dòng ngắn gọn vào mục *Anti-patterns Cấm* của `rules/<language>.md`.
3. Trình bày diff thay đổi cho Tech Lead phê duyệt trước khi áp dụng.
