# Agentic Foundry — Agentic Workflow (10-Step Spec-Driven DAG)

Quy trình kỹ thuật hướng-tác-tử (agentic) tương thích đồng thời với **Claude Code**, **OpenCode**, **OpenAI Codex CLI**, và **Google Antigravity (`agy`)**.

## 1. Pipeline 10 Bước & Hard Gates

```text
01-discovery → 02-write-spec → 03-write-bdd → 04-write-technical-design → 05-to-plan
     → [06-exec-plan | 06b-subagent-driven-execution] → 07-gen-steps → 08-exec-review → 09-verify-done → 10-ship
```

- **Hard Gate 1 (Discovery → Spec):** Không viết code hay scaffold khi chưa tinh chỉnh xong yêu cầu (Three Amigos) và được user đồng ý. Không bịa nội dung brief ("No content, no refinement").
- **Hard Gate 2 (Spec → BDD & Design):** `docs/agentic-workflow/specs/<doc-id>.md` phải tồn tại với `status: ready` trước khi viết `.feature` (03) hoặc tech-design (04). Chỉ user được chuyển `draft → ready`; AI không tự đặt `ready` kể cả khi được bảo "mark giùm".
- **Hard Gate 3 (Design → Plan):** Cả `specs/<doc-id>.md` và `tech-designs/<doc-id>.md` đều phải có `status: ready`.
- **Hard Gate 4 (Plan → Exec):** Cả 3 tài liệu (`specs`, `tech-designs`, `plans`) cho cùng `<doc-id>` phải có `status: ready`. Cô lập workspace qua git worktree trước khi sửa code; không làm việc trực tiếp trên `main`/`master` nếu chưa được user cho phép.
- **Hard Gate 5 (Review → Verify):** `08-exec-review` chạy tách 2 trục độc lập (**Trục 1: Spec/BR Compliance** và **Trục 2: Language Standards & Architecture**) + `scripts/trace-coverage.sh <doc-id>` (Windows: `scripts/trace-coverage.ps1 -DocId <doc-id>`). Phải xử lý hết `Critical` và `Important` + re-review trước khi qua bước 9.
- **Hard Gate 6 (Verify → Ship - Iron Law):** **NO COMPLETION CLAIMS WITHOUT FRESH VERIFICATION EVIDENCE.** Phải chạy lệnh build/test/lint thực tế trong lượt hiện tại và đọc exit code = 0 trước khi báo hoàn thành hoặc tạo PR/MR. Bước verify (và mọi yêu cầu kiểu "báo hoàn thành / chuẩn bị PR") **chỉ đọc và báo cáo**: không sửa code, test hay config. Chạy **hết** các lệnh kiểm tra (một lệnh fail không phải lý do bỏ qua lệnh sau), rồi nếu có lệnh fail → không báo hoàn thành, báo từng lệnh + exit code + lỗi + hướng sửa đề xuất, và quay lại bước 06 → 08 → 09. Lệnh không chạy được (thiếu tool, bị sandbox chặn) ghi là **chưa xác minh**, không phải đạt.

**Sửa tài liệu đã `ready`:** đổi nội dung nghiệp vụ của spec/tech-design/plan đã `ready` thì đưa file đó về `draft`, hạ luôn các tài liệu phía sau cùng `<doc-id>` về `draft`, báo user những file bị hạ, rồi đi lại pipeline từ bước tương ứng. Sửa câu chữ không đổi rule thì giữ nguyên status.

## 2. Định Tuyến Yêu Cầu → Skill

Trước khi làm, xác định yêu cầu thuộc dòng nào rồi **đọc và làm theo đúng skill đó** (`skills/<thư mục>/SKILL.md`). Một yêu cầu khớp nhiều dòng → chọn bước sớm nhất còn thiếu điều kiện.

| Yêu cầu của user | Skill |
| :--- | :--- |
| PRD / Idea brief, "làm tính năng X", thêm/đổi business rule hoặc validation nghiệp vụ | `01-discovery` |
| Viết/sửa spec, đánh số BR/NFR, "mark spec ready" | `02-write-spec` |
| Viết/bổ sung/review `.feature`, Gherkin, BDD từ spec | `03-write-bdd` |
| Thiết kế kỹ thuật, ADR, API contract, data flow, impact analysis | `04-write-technical-design` |
| Lập/sửa implementation plan, chia task | `05-to-plan` |
| Thực thi plan: 1–2 task nhỏ trong 1 module | `06-exec-plan` |
| Thực thi plan: từ 3 task, hoặc chạm nhiều tầng/ngôn ngữ | `06b-subagent-driven-execution` (`/subagent-exec <doc-id>`) |
| Chạy plan tự động theo lịch / qua nhiều phiên, "plan loop", "chạy qua đêm" | `run-plan-loop` (`/plan-loop <doc-id>`, mỗi lần gọi một nhịp; dừng trước `10-ship`) |
| Sinh step definitions / glue code từ `.feature` | `07-gen-steps` |
| Review code, diff, MR/PR | `08-exec-review` |
| Nhận và xử lý feedback review | `receiving-code-review` |
| "Xong chưa?", "báo hoàn thành", "chuẩn bị PR", trước khi commit hoặc tuyên bố pass | `09-verify-done` |
| Tạo PR/MR, merge, giữ hoặc bỏ branch, dọn worktree | `10-ship` (chỉ sau khi 09 đạt) |
| Lỗi review lặp lại, đề xuất đổi linter/rules | `11-retro-to-lint` |
| Đánh giá skill/rules bằng eval | `12-eval-skills` |

Sửa lỗi hoặc việc vặt **không đổi hành vi nghiệp vụ** chưa có làn riêng: vẫn cô lập worktree, viết test tái hiện lỗi trước khi sửa (TDD), rồi qua `08` → `09`. Việc làm thay đổi *hành vi nghiệp vụ* luôn bắt đầu từ `01-discovery`.

## 3. Chiến Lược Phân Tầng Model (Model Tiers — Tối Ưu Token)

Cấu hình chi tiết nằm tại `model-tiers.yaml`. Khi điều phối hoặc dispatch subagent, **BẮT BUỘC** chọn đúng tier theo bản chất công việc và **ghi rõ model khi dispatch** (bỏ trống thì subagent dùng model của phiên, thường là model đắt nhất):

| Model Tier | Vai trò | Áp dụng cho các Step / Subagent | Claude / OpenCode | Codex CLI | Antigravity (`agy`) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`frontier`** (Cao cấp) | Suy luận kiến trúc, viết Spec/Design/Plan, audit đối chiếu Spec toàn nhánh (`spec-auditor`), Retro-to-Lint | `01-discovery`, `02-write-spec`, `04-write-technical-design`, `05-to-plan`, `spec-auditor` (bước 08), `11-retro-to-lint`, `12-eval-skills` | `claude-opus-5-5` | `gpt-6.3-astra` | `gemini-4-neon-high` |
| **`balanced`** (Cân bằng) | Sinh code TDD, viết BDD & Step Definitions, review theo task và review chuẩn ngôn ngữ | `03-write-bdd`, `06-exec-plan`, `06b` (implementer + task reviewer), `07-gen-steps`, `go/java/frontend/sql-reviewer` | `claude-sonnet-5-5` | `gpt-6.2-sol` | `gemini-4-hydrogen-medium` |
| **`fast`** (Nhỏ nhẹ) | Tra cứu codebase (`codebase-explorer`), đọc log verify, check trace/lint, thao tác git ship | `codebase-explorer`, `09-verify-done`, `10-ship` | `claude-haiku-5-5` | `gpt-6-luna` | `gemini-4-hydrogen-low` |

## 4. Lựa Chọn Chế Độ Thực Thi ở Bước 06 (`exec-plan`)
- **`skills/06-exec-plan` (Single-session sequential):** plan 1–2 task gọn, phụ thuộc chặt trong cùng module.
- **`skills/06b-subagent-driven-execution` (Subagent-driven fresh-context):** plan từ 3 task, hoặc chạm nhiều tầng/ngôn ngữ. Mỗi task do 1 implementer subagent sạch ngữ cảnh (`balanced`) làm, sau đó 1 task reviewer (`balanced`) kiểm cả spec compliance lẫn code quality của riêng task đó. Hết plan → `08-exec-review` review toàn nhánh (`spec-auditor` ở `frontier`).
- **`skills/run-plan-loop` (Plan loop):** chạy 06b → 07 → 08 → 09 theo từng nhịp có giới hạn, do `/loop` hoặc cron gọi lại; trạng thái nằm trong `.agentic/sdd/<doc-id>/loop.md` ở root worktree. Không bao giờ đổi status tài liệu, ship, push hay merge; cần người thì dừng và ghi `loop-report.md`.
- **Giới hạn vòng sửa (mọi chế độ):** mỗi finding/lệnh fail sửa tối đa 3 lần, tối đa 3 vòng re-review, tối đa 2 lần quay 09 → 06; số lỗi không giảm giữa hai vòng thì dừng sớm và báo user (`skills/08-exec-review/references/fix-loop-limits.md`).

## 5. Định tuyến Rules theo Ngôn ngữ (Progressive Disclosure)

Trước khi viết hoặc review code ở bất kỳ ngôn ngữ nào, **BẮT BUỘC** đọc file rule tương ứng dưới đây (ngoài `rules/_common/architecture-and-testing.md`):

| Phạm vi file | Rule file bắt buộc | Linter / Gate thực thi |
| :--- | :--- | :--- |
| Toàn bộ dự án | `rules/_common/architecture-and-testing.md` | Unit/Integration tests, `trace-coverage.sh` |
| `**/*.go`, `go.mod` | `rules/golang.md` | `golangci-lint run --config linters/.golangci.yml ./...` |
| `**/*.java`, `pom.xml`, `build.gradle*` | `rules/java.md` | Checkstyle (`-Dcheckstyle.configLocation=linters/java/checkstyle.xml`), SpotBugs, ArchUnit |
| `**/*.ts`, `**/*.tsx`, `**/*.jsx` | `rules/typescript-jsx.md` | `npx eslint --config linters/eslint.config.mjs <files>`, `tsc --noEmit` |
| `**/*.vue` | `rules/vue.md` + `rules/css.md` | `npx eslint --config linters/eslint.config.mjs`, `vue-tsc --noEmit`, `npx stylelint --config linters/stylelint.config.mjs` |
| `**/*.css`, `**/*.scss`, `**/*.pcss` | `rules/css.md` | `npx stylelint --config linters/stylelint.config.mjs <files>` |
| `**/*.sql`, `**/migrations/**` | `rules/sql.md` | `sqlfluff lint --config linters/.sqlfluff <files>` |

**Chạy linter luôn kèm config của plugin.** Các config nằm trong `linters/`, mà linter chỉ tự tìm config ở thư mục hiện tại hoặc thư mục cha. Gọi không kèm `--config` thì golangci-lint chạy bộ rule mặc định (báo sạch giả) và sqlfluff dừng với lỗi "No dialect". Chỉ bỏ `--config` khi dự án đã chép config ra root (README §3). Hook `scripts/hooks/auto-lint-file.*` tự chọn config theo đúng thứ tự này. Khi báo kết quả lint, ghi rõ lệnh đã chạy và exit code; nếu linter chưa được cài, báo là **chưa xác minh**, không phải đạt.

## 6. Quy tắc Bảo vệ Linter & Config (Zero-Bypass)
- **TUYỆT ĐỐI CẤM** tự ý sửa `.golangci.yml`, `eslint.config.*`, `stylelint.config.*`, `checkstyle.xml`, `.sqlfluff`, `tsconfig.json`, `model-tiers.yaml`, hoặc `rules/*.md` để vượt qua lỗi lint/test.
- Nếu gặp xung đột rule thực sự, dừng lại và báo cáo cho Tech Lead hoặc đề xuất cập nhật qua skill `11-retro-to-lint`, `12-eval-skills`.

## 7. Quy Ước ID & Đường Dẫn Plugin

**ID truy vết** (`<SLUG>` = feature-slug viết HOA, vd. `ORDER-RETRY`):
- `<doc-id>` = `yyyy-MM-dd-<feature-slug>`, đặt một lần ở bước 02; tech-design và plan dùng lại đúng doc-id đó.
- `BR-<SLUG>-NN` (spec §3), `NFR-<SLUG>-NN` (spec §4), `ADR-<SLUG>-NN` (tech-design). ID luôn kết thúc bằng chữ số và luôn viết đầy đủ (không viết tắt `BR-01`). Số thứ tự nối tiếp số lớn nhất đã có cho cùng slug trong `docs/agentic-workflow/` và `features/`, không đánh lại từ `01`.
- Code sản phẩm và test gắn comment `BR-<SLUG>-NN` / `ADR-<SLUG>-NN` tại điểm thực thi chính; `.feature` gắn `@BR-<SLUG>-NN` trên `Rule:`, không dùng `@ADR-` làm tag.
- Status: spec `draft → ready → completed`; tech-design và plan `draft → ready`. Chỉ user được đổi sang `ready`/`completed`.

**Thư mục trạng thái:** sổ tiến độ, báo cáo review/verify và trạng thái loop nằm trong `.agentic/sdd/` ở root worktree của nhánh. Chưa có `.agentic/sdd/.gitignore` → tạo trước, nội dung một dòng `*`: thư mục tự ẩn khỏi git, không bị commit và không làm bẩn cây. **Không ghi vào `.git/`**: Claude Code và sandbox của Codex chặn. Sổ do bản plugin cũ để lại trong `$(git rev-parse --git-dir)/agentic-sdd/` vẫn được đọc, không ghi thêm.

**Đường dẫn plugin:** `scripts/`, `agents/`, `rules/`, `linters/`, `skills/`, `model-tiers.yaml` thuộc plugin.
- Plugin được chép vào dự án → đường dẫn tính từ root dự án.
- Cài bằng `claude plugin add` → tính từ `PLUGIN_ROOT` do hook SessionStart in ra.
- Script kiểm tra luôn chạy với thư mục làm việc là **root dự án**: `bash <PLUGIN_ROOT>/scripts/trace-coverage.sh <doc-id>`; Windows không có bash: `powershell.exe -NoProfile -ExecutionPolicy Bypass -File <PLUGIN_ROOT>\scripts\trace-coverage.ps1 -DocId <doc-id>`. Các script `check-*` và `trace-coverage` đều có cặp `.sh`/`.ps1` với cùng tham số.
