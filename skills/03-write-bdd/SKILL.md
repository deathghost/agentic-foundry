---
name: write-bdd
description: Step 3 — Translate Business Rules from spec into declarative Gherkin .feature files traced by @BR-ID.
model: claude-sonnet-5-5
---
# Step 03: Write-BDD — Living Docs Gherkin

1. Đọc `docs/agentic-workflow/specs/<doc-id>.md`. Không tự invent rule ngoài spec.
2. Tạo file `./features/<module>/<sub-module>/<name>.feature`.
3. Gắn tag `@BR-<ID>` tại mỗi `Rule:`, viết declarative (mô tả ý định nghiệp vụ, không gắn selector UI), tiếng Việt cho step description + English Gherkin keywords (`Feature`, `Rule`, `Scenario`, `Given`, `When`, `Then`).
4. Chạy `./scripts/check-bdd-tracing.sh` để xác minh không trùng hoặc sai lệch `BR-ID`.
