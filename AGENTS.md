# Agentic Foundry — Agentic Workflow (10-Step Spec-Driven DAG)

Quy trình kỹ thuật hướng-tác-tử (agentic) tương thích đồng thời với **Claude Code**, **OpenCode**, **OpenAI Codex CLI**, và **Google Antigravity (`agy`)**.

## 1. Pipeline 10 Bước & Hard Gates

```text
01-discovery → 02-write-spec → 03-write-bdd → 04-write-technical-design → 05-to-plan
     → [06-exec-plan | 06b-subagent-driven-execution] → 07-gen-steps → 08-exec-review → 09-verify-done → 10-ship
```

- **Hard Gate 1 (Discovery → Spec):** Không viết code hay scaffold khi chưa tinh chỉnh xong yêu cầu (Three Amigos) và được user đồng ý. Không bịa nội dung brief ("No content, no refinement").
- **Hard Gate 2 (Spec → Design):** `docs/agentic-workflow/specs/<doc-id>.md` phải tồn tại với `status: ready` (chỉ user được phép chuyển `draft -> ready`).
- **Hard Gate 3 (Design → Plan):** Cả `specs/<doc-id>.md` và `tech-designs/<doc-id>.md` đều phải có `status: ready`.
- **Hard Gate 4 (Plan → Exec):** Cả 3 tài liệu (`specs`, `tech-designs`, `plans`) cho cùng `<doc-id>` phải có `status: ready`. Cô lập workspace qua git worktree trước khi sửa code; không làm việc trực tiếp trên `main`/`master` nếu chưa được user cho phép.
- **Hard Gate 5 (Review → Verify):** `08-exec-review` chạy tách 2 trục độc lập (**Trục 1: Spec/BR Compliance** và **Trục 2: Language Standards & Architecture**) + `scripts/trace-coverage.sh <doc-id> (hoặc scripts/trace-coverage.ps1 -DocId <doc-id> trên Windows)`. Phải xử lý hết `Critical` và `Important` + re-review trước khi qua bước 9.
- **Hard Gate 6 (Verify → Ship - Iron Law):** **NO COMPLETION CLAIMS WITHOUT FRESH VERIFICATION EVIDENCE.** Phải chạy lệnh build/test/lint thực tế trong lượt hiện tại và đọc exit code = 0 trước khi báo hoàn thành hoặc tạo PR/MR.

## 2. Chiến Lược Phân Tầng Model (Model Tiers — Tối Ưu Token)

Cấu hình chi tiết nằm tại `model-tiers.yaml`. Khi điều phối hoặc dispatch subagent, **BẮT BUỘC** chọn đúng tier theo bản chất công việc:

| Model Tier | Vai trò | Áp dụng cho các Step / Subagent | Claude / OpenCode | Codex CLI | Antigravity (`agy`) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`frontier`** (Cao cấp) | Suy luận kiến trúc, viết Spec/Design/Plan, audit đối chiếu Spec (`spec-auditor`), Retro-to-Lint | `01-discovery`, `02-write-spec`, `04-write-technical-design`, `05-to-plan`, `spec-auditor`, `11-retro-to-lint`, `12-eval-skills` | `claude-opus-5-5` | `gpt-6.3-astra` | `gemini-4-neon-high` |
| **`balanced`** (Cân bằng) | Sinh code TDD, viết BDD & Step Definitions, review chuẩn ngôn ngữ | `03-write-bdd`, `06-exec-plan`, `06b-subagent-driven-execution` (implementer), `07-gen-steps`, `go/java/frontend/sql-reviewer` | `claude-sonnet-5-5` | `gpt-6.2-sol` | `gemini-4-hydrogen-medium` |
| **`fast`** (Nhỏ nhẹ) | Tra cứu codebase (`codebase-explorer`), đọc log verify, check trace/lint, thao tác git ship | `codebase-explorer`, `09-verify-done`, `10-ship` | `claude-haiku-5-5` | `gpt-6-luna` | `gemini-4-hydrogen-low` |

## 3. Lựa Chọn Chế Độ Thực Thi ở Bước 06 (`exec-plan`)
- **`skills/06-exec-plan` (Single-session sequential):** Phù hợp plan nhỏ (1–3 tasks gọn, phụ thuộc chặt chẽ trong cùng 1–2 file).
- **`skills/06b-subagent-driven-execution` (Subagent-driven fresh-context):** Phù hợp plan nhiều task (>= 3 tasks) hoặc chạm nhiều tầng/ngôn ngữ. Mỗi task chạy trong 1 subagent sạch ngữ cảnh (`balanced`), kèm 2 cổng review nhẹ sau mỗi task (**Spec compliance `frontier`** -> **Code quality `balanced`**).

## 4. Định tuyến Rules theo Ngôn ngữ (Progressive Disclosure)

Trước khi viết hoặc review code ở bất kỳ ngôn ngữ nào, **BẮT BUỘC** đọc file rule tương ứng dưới đây (ngoài `rules/_common/architecture-and-testing.md`):

| Phạm vi file | Rule file bắt buộc | Linter / Gate thực thi |
| :--- | :--- | :--- |
| Toàn bộ dự án | `rules/_common/architecture-and-testing.md` | Unit/Integration tests, `trace-coverage.sh` |
| `**/*.go`, `go.mod` | `rules/golang.md` | `golangci-lint run` (`.golangci.yml`) |
| `**/*.java`, `pom.xml`, `build.gradle*` | `rules/java.md` | Checkstyle, SpotBugs, ArchUnit |
| `**/*.ts`, `**/*.tsx`, `**/*.jsx` | `rules/typescript-jsx.md` | `eslint` (`eslint.config.mjs`), `tsc --noEmit` |
| `**/*.vue` | `rules/vue.md` + `rules/css.md` | `eslint`, `vue-tsc --noEmit`, `stylelint` |
| `**/*.css`, `**/*.scss`, `**/*.pcss` | `rules/css.md` | `stylelint` (`stylelint.config.mjs`) |
| `**/*.sql`, `**/migrations/**` | `rules/sql.md` | `sqlfluff lint` (`.sqlfluff`) |

## 5. Quy tắc Bảo vệ Linter & Config (Zero-Bypass)
- **TUYỆT ĐỐI CẤM** tự ý sửa `.golangci.yml`, `eslint.config.*`, `stylelint.config.*`, `checkstyle.xml`, `.sqlfluff`, `tsconfig.json`, `model-tiers.yaml`, hoặc `rules/*.md` để vượt qua lỗi lint/test.
- Nếu gặp xung đột rule thực sự, dừng lại và báo cáo cho Tech Lead hoặc đề xuất cập nhật qua skill `11-retro-to-lint`, `12-eval-skills`.
