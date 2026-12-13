---
name: exec-review
description: Step 8 — 2-axis parallel code review (Spec/BR compliance vs Language Architecture & Standards) plus BR/ADR trace coverage check.
model: claude-sonnet-5-5
---
# Step 08: Exec-Review — Review Code 2 Trục Độc Lập

1. **Linter & Trace Gate:**
   - Chạy `./scripts/trace-coverage.sh <doc-id>` để xác nhận mọi `BR-ID` có >= 1 PROD + >= 1 TEST trace, mọi `ADR-ID` có >= 1 code trace.
   - Chạy linter tĩnh tương ứng với các file thay đổi.
2. **Dynamic Fan-Out (Read-Only Subagents):**
   Lấy `BASE_SHA=$(./scripts/resolve-base-sha.sh)` và `HEAD_SHA=$(git rev-parse HEAD)`:
   - **Trục 1 (Luôn chạy):** Dispatch `agents/spec-auditor.md` đối chiếu diff với `specs/<doc-id>.md` và `tech-designs/<doc-id>.md`.
   - **Trục 2 (Theo ngôn ngữ trong diff):**
     - Có `*.go` -> Dispatch `agents/go-reviewer.md`
     - Có `*.java` -> Dispatch `agents/java-reviewer.md`
     - Có `*.ts`, `*.tsx`, `*.jsx`, `*.vue`, `*.css`, `*.scss` -> Dispatch `agents/frontend-reviewer.md`
     - Có `*.sql` -> Dispatch `agents/sql-db-reviewer.md`
3. **Báo cáo tách trục & Xử lý feedback:**
   - Trình bày 2 bảng riêng: **Bảng A (Spec & Architecture)** và **Bảng B (Language Standards & Security)**.
   - Áp dụng skill `receiving-code-review`: kiểm chứng finding trước khi sửa; bắt buộc sửa mọi lỗi `Critical` và `Important` và chạy re-review cho tới khi sạch.
