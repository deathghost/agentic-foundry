---
name: exec-review
description: >-
  Bước 08 — review toàn nhánh theo 2 trục độc lập: Trục 1 đối chiếu spec/BR/ADR (spec-auditor, frontier), Trục 2 chuẩn
  ngôn ngữ & kiến trúc (reviewer theo ngôn ngữ, balanced), cộng gate trace-coverage và linter; gom finding theo mức
  Critical/Important/Minor, sửa và re-review tới khi sạch. Dùng khi: hết plan (06/06b/07), review diff/MR/PR, hoặc review lại sau khi sửa.
  Trigger: "review code", "review nhánh", "review MR", "review PR", "code review", "re-review".
  KHÔNG dùng khi: review từng task trong 06b (dùng task reviewer của 06b), nhận và xử lý feedback (→ receiving-code-review).
model: claude-sonnet-5-5
---
# Step 08: Exec-Review — Review Code 2 Trục Độc Lập

## 1. Phạm vi review
- **Mặc định — toàn nhánh:** `BASE=$(bash scripts/resolve-base-sha.sh)` (merge-base với nhánh gốc), `HEAD=$(git rev-parse HEAD)`.
- **Re-review sau khi sửa:** BASE = HEAD của lượt review trước; chỉ review phần sửa và kiểm finding cũ đã đóng.
- **Thư mục trạng thái:** `.agentic/sdd/` ở root worktree. Chưa có `.agentic/sdd/.gitignore` → tạo trước, nội dung một dòng `*`: thư mục tự ẩn khỏi git, không bị commit và không làm bẩn cây. Không ghi vào `.git/` (Claude Code và sandbox của Codex chặn).
- Gói review ra file, không dán vào ngữ cảnh: `{ git log --oneline $BASE..$HEAD; git diff --stat $BASE..$HEAD; git diff $BASE..$HEAD; } > .agentic/sdd/review-<HEAD7>.diff` (`<HEAD7>` = `git rev-parse --short=7 HEAD`).

## 2. Gate tự động (chạy trước, ở root dự án)
- `bash scripts/trace-coverage.sh <doc-id>` (Windows: `trace-coverage.ps1 -DocId <doc-id>`): mỗi BR có ≥1 trace trong code sản phẩm và ≥1 trong test; mỗi ADR có ≥1 trace trong code. **Mỗi gap là một finding Critical.**
- Ghi vào báo cáo từng lệnh gate đã chạy kèm exit code (`trace-coverage`, linter, `check-bdd-tracing`). Lệnh không chạy được → **chưa xác minh**, không phải đạt; khi đó Kết luận tối đa là **Ready with fixes**.
- Linter theo ngôn ngữ của file thay đổi (AGENTS.md §5, luôn kèm `--config`). Lỗi lint → finding Important.
- Có `.feature` → `check-bdd-tracing <doc-id>`.

## 3. Fan-out reviewer (read-only, song song, ghi rõ model)
| Trục | Agent | Tier | Khi nào |
|---|---|---|---|
| 1 — Spec/BR/ADR | `agents/spec-auditor.md` | `frontier` | Luôn chạy |
| 2 — Go | `agents/go-reviewer.md` | `balanced` | Diff có `*.go` |
| 2 — Java | `agents/java-reviewer.md` | `balanced` | Diff có `*.java` |
| 2 — Frontend | `agents/frontend-reviewer.md` | `balanced` | Diff có `*.ts/tsx/jsx/vue/css/scss` |
| 2 — SQL | `agents/sql-db-reviewer.md` | `balanced` | Diff có `*.sql` hoặc `migrations/` |

**Đúng cỡ:** diff nhỏ (< ~200 dòng, 1 ngôn ngữ) → có thể gộp Trục 2 vào một reviewer; Trục 1 luôn tách riêng. Mỗi reviewer nhận: đường dẫn gói review, spec, tech-design, plan (Global Constraints), rules tương ứng, `references/review-checklist.md`, và danh sách Minor từ sổ 06b nếu có. Không dặn reviewer bỏ qua hay hạ mức finding.

## 4. Hợp nhất & báo cáo
- **Gate:** `| Lệnh | Exit code | Số gap/lỗi |` cho mọi lệnh ở mục 2.
- **Bảng A — Spec & Architecture** (Trục 1 + gap trace) và **Bảng B — Language Standards & Security** (Trục 2 + lint).
- Mỗi dòng: `Mức | file:dòng | vấn đề | BR/ADR/rule | cách sửa`. Gộp finding trùng giữa các reviewer.
- Kết luận: **Ready to merge** / **Ready with fixes** / **Not ready**, kèm lý do 1–2 câu.
- **Lưu báo cáo** (mỗi lượt review, kể cả re-review) vào `.agentic/sdd/review-<HEAD7>.md` — đây là bằng chứng `10-ship` đọc:
  ```
  head: <git rev-parse HEAD, đủ 40 ký tự>
  doc-id: <doc-id | none>
  verdict: Ready to merge | Ready with fixes | Not ready
  open: <số Critical> critical, <số Important> important, <số gate chưa xác minh> unverified
  ```
  rồi bảng Gate, Bảng A, Bảng B và danh sách Minor ghi nợ. Không sửa tay file này sau khi ghi; review lại thì ghi file mới theo HEAD mới.

## 5. Xử lý finding
- Áp dụng `receiving-code-review`: kiểm chứng từng finding với code trước khi sửa; finding sai → phản biện bằng bằng chứng.
- Sửa mọi **Critical** và **Important** (qua 06/06b — một subagent fix nhận toàn bộ danh sách), rồi **re-review** với BASE = HEAD lượt trước tới khi sạch, trong **giới hạn vòng sửa** (`references/fix-loop-limits.md`): tối đa 3 lần sửa cho mỗi dấu vân tay finding, tối đa 3 vòng re-review toàn nhánh; số Critical + Important không giảm giữa hai vòng → dừng sớm. Hết giới hạn → DỪNG, báo user theo mục "Báo user khi dừng", không ép qua 09.
- **Minor**: liệt kê cho user quyết sửa hay ghi nợ.
- Finding mâu thuẫn với plan/spec đã ready → user quyết; không tự sửa ngược tài liệu.
- Lỗi lặp lại ≥2 lần → gợi ý `11-retro-to-lint`.

Sạch → `09-verify-done`.
