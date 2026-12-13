---
name: gen-steps
description: Step 7 — Generate Cucumber step definitions and API/Page objects from .feature files after implementation exists.
model: claude-sonnet-5-5
---
# Step 07: Gen-Steps — Sinh Step Definitions

1. Xác định file `.feature` theo `<doc-id>` hoặc `@BR-<ID>`.
2. Quét step definitions / Page Objects / API Clients hiện có để tránh trùng lặp (ambiguous steps).
3. Sinh glue code tương ứng tag (`@api`, `@web`, `@integration`) tuân thủ `rules/typescript-jsx.md` và conventions của repo.
4. Kiểm tra compile (`tsc --noEmit`) và chạy thử scenario trước khi báo hoàn tất.
