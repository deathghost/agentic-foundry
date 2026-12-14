---
name: retro-to-lint
description: >-
  Biến finding review lặp lại (Critical/Important ≥2 lần) thành rule linter tất định hoặc 1–2 dòng anti-pattern trong
  rules/<lang>.md; chỉ đề xuất diff để Tech Lead duyệt, không tự áp dụng vào config được bảo vệ.
  Dùng khi: cùng một lỗi review xuất hiện nhiều lần, hoặc user muốn siết linter/rules.
  Trigger: "retro", "lỗi lặp lại", "thêm rule lint", "đề xuất linter", "siết rules".
  KHÔNG dùng khi: muốn nới/tắt rule để lint pass (bị cấm — AGENTS.md §6), sửa một finding đơn lẻ (→ receiving-code-review).
model: claude-opus-5-5
---
# Skill: Retro-to-Lint — Chuyển Lỗi Review Thành Luật Cứng

1. Thu thập các finding mức `Critical` / `Important` lặp lại >= 2 lần trong quá trình review.
2. Phân loại:
   - **Bắt được bằng công cụ tĩnh:** Viết snippet rule cho `.golangci.yml` (`depguard`/`revive`), `eslint.config.mjs` (`no-restricted-syntax`), `stylelint.config.mjs`, `.sqlfluff`, hoặc `ArchUnit`.
   - **Quy ước thiết kế:** Bổ sung 1–2 dòng ngắn gọn vào mục *Anti-patterns Cấm* của `rules/<language>.md`.
3. Trình bày diff thay đổi cho Tech Lead phê duyệt trước khi áp dụng.
