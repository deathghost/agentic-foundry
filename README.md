# Agentic Foundry Plugin — Hướng Dẫn Cài Đặt & Sử Dụng Đa Nền Tảng

Gói plugin hoàn chỉnh triển khai **Quy trình Kỹ thuật Agentic 10 Bước (Spec-Driven DAG)** tích hợp sẵn:
- **Chế độ thực thi Subagent-Driven (`06b-subagent-driven-execution` / `/subagent-exec`):** Chia mỗi task trong plan cho một subagent sạch ngữ cảnh (fresh context) + một task reviewer (`balanced`) kiểm cả spec compliance lẫn chất lượng sau mỗi task; điều phối qua file brief/report và sổ tiến độ để không tràn context window. Hết plan, `08-exec-review` review toàn nhánh với `spec-auditor` (`frontier`).
- **Plan loop (`run-plan-loop` / `/plan-loop`):** chạy plan đã ready theo từng nhịp có giới hạn (06b → 07 → 08 → 09), gọi lại bằng `/loop` hoặc cron, trạng thái lưu trên đĩa, dừng trước ship. Mọi vòng sửa (06, 06b, 08, 09) có giới hạn số lần thử và phát hiện không tiến triển.
- **Phân tầng Model tối ưu Token (`model-tiers.yaml`):** Tự động gán model theo đúng độ phức tạp từng bước (`frontier` cho viết Spec/Design/Plan & Spec Audit; `balanced` cho sinh code TDD & review ngôn ngữ; `fast` cho tra cứu codebase, verify & ship).
- **Bộ Rules chuẩn hóa cho 7 ngôn ngữ:** Golang, Java, TypeScript, JSX, Vue 3, CSS, SQL (kèm `_common/architecture-and-testing.md`).
- **Cấu hình Linter cứng (`linters/`):** `.golangci.yml`, `eslint.config.mjs`, `stylelint.config.mjs`, `.sqlfluff`, `checkstyle.xml`, và `ArchitectureTest.java` (ArchUnit).
- **Hooks chống vượt rào (Zero-Bypass):** Tự động chặn AI agent sửa file cấu hình linter/rules/model-tiers (`protect-linter-configs`), tự động chạy linter trên từng file vừa chỉnh sửa (`auto-lint-file`), và kiểm tra `.feature`/plan ngay khi được ghi (`check-bdd-tracing`, `check-plan-ownership`). Claude Code nạp hooks từ `hooks/hooks.json`.
- **Tương thích 4 nền tảng:** **Claude Code**, **OpenCode**, **OpenAI Codex CLI**, và **Google Antigravity (`agy`)**.

---

## 1. Cấu Trúc Thư Mục Sau Khi Giải Nén

```text
agentic-foundry/
├── AGENTS.md                        # Nguồn điều phối chuẩn cho Codex CLI, OpenCode & Multi-agent
├── CLAUDE.md                        # Entrypoint cho Claude Code (@AGENTS.md)
├── GEMINI.md                        # Entrypoint cho Antigravity CLI (@AGENTS.md)
├── model-tiers.yaml                 # Bảng cấu hình Model Tiers cho từng step & subagent
├── .claude-plugin/plugin.json         # Manifest cho Claude Code
├── hooks/hooks.json                 # Hooks SessionStart/PreToolUse/PostToolUse (Claude Code nạp khi cài plugin)
├── commands/                        # /subagent-exec và /plan-loop cho Claude Code
├── .claude/
│   └── rules/                       # Rules nạp tự động theo YAML frontmatter paths:
├── .opencode/
│   ├── opencode.json                # Cấu hình agent tiers (architect/builder/explorer) & plugin
│   ├── commands/                    # /subagent-exec và /plan-loop cho OpenCode
│   └── plugins/foundry-gates.ts     # Hook chặn sửa linter & auto-lint cho OpenCode
├── .codex/config.toml               # Cấu hình profiles [frontier], [balanced], [fast] cho Codex CLI
├── .gemini/settings.json            # Cấu hình mặc định cho Antigravity CLI
├── rules/                           # Nguồn sự thật duy nhất (Single Source of Truth) cho 7 ngôn ngữ
├── agents/                          # 6 Subagents: spec-auditor, codebase-explorer, go/java/frontend/sql-reviewer
├── skills/                          # 10 bước + 06b + run-plan-loop + 11-retro-to-lint + 12-eval-skills + receiving-code-review (chi tiết dài ở skills/*/references/)
├── scripts/                         # Shell scripts kiểm tra gate, trace coverage và linter hooks
├── evals/                           # Bộ eval 4 lớp: scenarios.json + rubric.md (chấm chữ), eval-cases.json + fixtures/ (chạy agent thật)
└── linters/                         # File cấu hình mẫu cho Go, JS/TS/Vue, CSS, SQL, Java
```

---

## 2. Cơ Chế Phân Tầng Model Tối Ưu Token (`model-tiers.yaml`)

| Tier | Mục đích | Các Step / Agent sử dụng | Claude / OpenCode | Codex CLI | Antigravity (`agy`) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`frontier`** | Suy luận sâu, viết Spec/Design/Plan, Audit Spec, Retro | `01-discovery`, `02-write-spec`, `04-write-technical-design`, `05-to-plan`, `spec-auditor`, `11-retro-to-lint` | `claude-opus-5-5` | `--profile frontier` (`gpt-6.3-astra`) | `gemini-4-neon-high` |
| **`balanced`** | Sinh code TDD, viết BDD/Step-defs, Review ngôn ngữ | `03-write-bdd`, `06-exec-plan`, `06b-subagent-driven-execution`, `07-gen-steps`, `go/java/frontend/sql-reviewer` | `claude-sonnet-5-5` | `--profile balanced` (`gpt-6.2-sol`) | `gemini-4-hydrogen-medium` |
| **`fast`** | Tra cứu codebase, đọc log verify, check trace, git ship | `codebase-explorer`, `09-verify-done`, `10-ship` | `claude-haiku-5-5` | `--profile fast` (`gpt-6-luna`) | `gemini-4-hydrogen-low` |

---

## 3. Hướng Dẫn Cài Đặt & Chạy Subagent-Driven Execution

### Lưu ý riêng cho Windows (PowerShell / Git Bash)
- Mọi script trong `scripts/` và `scripts/hooks/` đều có cặp song song **`.sh`** (macOS/Linux/Git Bash) và **`.ps1`** (Windows PowerShell 5.1 / `pwsh` 7+).
- Nếu dùng PowerShell trên Windows và gặp chặn chạy script local, chạy một lần:
  ```powershell
  Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
  ```
- Ví dụ chạy kiểm tra trace trên Windows:
  ```powershell
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\trace-coverage.ps1 -DocId 2026-12-13-payment-retry
  ```

### Bước chung: Giải nén & cấp quyền thực thi script
```bash
chmod +x scripts/*.sh scripts/hooks/*.sh
```
Chép các file linter cần dùng từ `linters/` ra root repo (`.golangci.yml`, `eslint.config.mjs`, `stylelint.config.mjs`, `.sqlfluff`, `java/checkstyle.xml`).

#### Dự án Go: thay module path trong `.golangci.yml` (bắt buộc)
Rule `depguard` (`domain-isolation`, `service-isolation`) cấm import theo đường dẫn gói đầy đủ, vì depguard chỉ khớp `pkg` theo tiền tố và không hỗ trợ wildcard. Config mẫu dùng module path giả `example.com/your-module`. **Nếu không thay, các rule cấm domain/service import `transport`/`repository` sẽ âm thầm không có tác dụng.**

Bước này do người làm: hook `protect-linter-configs` chặn agent sửa `.golangci.yml`. Chạy tại root dự án (thư mục có `go.mod`), trên bản `.golangci.yml` vừa chép ra root (hoặc `linters/.golangci.yml` nếu dùng config tại chỗ):

```bash
MOD=$(go list -m) && sed -i "s#example.com/your-module#$MOD#g" .golangci.yml
```

```powershell
$mod = go list -m; $f = (Resolve-Path .golangci.yml).Path; [IO.File]::WriteAllText($f, [IO.File]::ReadAllText($f).Replace("example.com/your-module", $mod))
```

Kiểm tra (exit 0 là đạt). Script báo lỗi khi config còn module path giả, khi `pkg` của depguard dùng biến khác `$gostd`, khi config v2 còn khóa v1 `linters-settings:`, và chạy thêm `golangci-lint config verify` nếu đã cài:

```bash
./scripts/check-golangci-config.sh
```

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\check-golangci-config.ps1
```

Repo nhiều module (`go.work`): `go list -m` in nhiều dòng. Khi đó tự điền module path của từng module cần chặn vào mục `deny`.

> Dự án đã chép `.golangci.yml` hoặc `.sqlfluff` trước ngày 2026-12-20 cần chép lại bản mới: bản cũ khiến `depguard`, ngưỡng `gocyclo` và rule viết hoa của sqlfluff không có tác dụng. Lý do và bằng chứng: [`docs/proposals/2026-12-13-fix-linter-configs.md`](docs/proposals/2026-12-13-fix-linter-configs.md).

### A. Claude Code
```bash
claude plugin add ./agentic-foundry
```
Khi cài dạng plugin, Claude Code chỉ nạp `skills/`, `agents/`, `commands/` và `hooks/hooks.json`; nó **không** đọc `AGENTS.md`/`CLAUDE.md` hay `.claude/settings.json` bên trong plugin. Vì vậy hook `SessionStart` (`scripts/hooks/session-start.sh`) in `AGENTS.md` cùng `PLUGIN_ROOT` vào đầu mỗi phiên, để agent có bảng định tuyến và biết đường dẫn script. Nếu dự án đã có `AGENTS.md` giống hệt bản của plugin (plugin được chép vào dự án), hook bỏ qua để không nạp trùng.

Hooks chạy bằng `bash` (Windows: Git Bash). `scripts/hooks/run-hook.sh` ưu tiên bản `.ps1` khi có `powershell.exe`/`pwsh`, nếu không thì chạy bản `.sh`.
Chạy plan theo subagent-driven:
```text
/subagent-exec 2026-12-13-payment-retry
```
Hoặc chạy plan theo lịch, mỗi 30 phút một nhịp, tới khi verify đạt hoặc loop dừng (xem `skills/run-plan-loop/references/loop-contract.md` cho Codex/OpenCode/agy qua cron):
```text
/loop 30m /plan-loop 2026-12-13-payment-retry
```

### B. OpenCode
Mở `opencode` tại root repo và chạy `/subagent-exec <doc-id>`.

### C. OpenAI Codex CLI
Copy `.codex/config.toml` vào `~/.codex/config.toml` (hoặc dùng trực tiếp trong repo):
```bash
codex --profile frontier "Thực hiện skills/05-to-plan/SKILL.md cho doc-id 2026-12-13-payment-retry"
codex --profile balanced "Thực hiện skills/06b-subagent-driven-execution/SKILL.md cho doc-id 2026-12-13-payment-retry"
codex --profile fast "Thực hiện skills/09-verify-done/SKILL.md cho doc-id 2026-12-13-payment-retry"
```

### D. Google Antigravity (`agy`)
Khởi chạy `agy` tại thư mục dự án (đọc `GEMINI.md` và `model-tiers.yaml`) và điều phối theo từng bước từ `skills/01-discovery` tới `skills/10-ship`.

---

## 4. Đánh Giá Chính Plugin (Eval)

Sau khi sửa skill, rules hay hook, chạy từ rẻ tới đắt (chi tiết ở `skills/12-eval-skills/SKILL.md`):

```bash
python scripts/check-plugin-static.py                      # lớp 1: check tất định, vài giây, exit 1 khi có lỗi
python scripts/run-scenario-evals.py                       # lớp 2: scenario chấm chữ (routing / gates / loop)
python scripts/run-scenario-evals.py --batch none --rubric all --judges 2   # lớp 3: rubric 6 tiêu chí cho mọi skill
python scripts/run-skill-evals.py --platform claude --case 'eval-0[1-4]-*' --runs 3   # lớp 4: agent thật trên fixture
```

Lớp 2–3 chỉ chứng minh chữ trong skill đủ chặt; gate quan trọng cần thêm case lớp 4. Thêm skill mới thì phải có dòng định tuyến trong AGENTS.md §2 và ít nhất một scenario hoặc eval case, nếu không lớp 1 báo fail.
