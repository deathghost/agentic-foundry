# Agentic Foundry Plugin — Hướng Dẫn Cài Đặt & Sử Dụng Đa Nền Tảng

Gói plugin hoàn chỉnh triển khai **Quy trình Kỹ thuật Agentic 10 Bước (Spec-Driven DAG)** tích hợp sẵn:
- **Chế độ thực thi Subagent-Driven (`06b-subagent-driven-execution` / `/subagent-exec`):** Chia mỗi task trong plan cho một subagent sạch ngữ cảnh (fresh context) + review 2 bước sau mỗi task (Spec compliance -> Code quality) để tránh tràn context window.
- **Phân tầng Model tối ưu Token (`model-tiers.yaml`):** Tự động gán model theo đúng độ phức tạp từng bước (`frontier` cho viết Spec/Design/Plan & Spec Audit; `balanced` cho sinh code TDD & review ngôn ngữ; `fast` cho tra cứu codebase, verify & ship).
- **Bộ Rules chuẩn hóa cho 7 ngôn ngữ:** Golang, Java, TypeScript, JSX, Vue 3, CSS, SQL (kèm `_common/architecture-and-testing.md`).
- **Cấu hình Linter cứng (`linters/`):** `.golangci.yml`, `eslint.config.mjs`, `stylelint.config.mjs`, `.sqlfluff`, `checkstyle.xml`, và `ArchitectureTest.java` (ArchUnit).
- **Hooks chống vượt rào (Zero-Bypass):** Tự động chặn AI agent sửa file cấu hình linter/rules/model-tiers (`protect-linter-configs.sh`) và tự động chạy linter trên từng file vừa chỉnh sửa (`auto-lint-file.sh`).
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
├── .claude/
│   ├── settings.json                # Hooks PreToolUse & PostToolUse cho Claude Code
│   ├── commands/subagent-exec.md    # Lệnh /subagent-exec cho Claude Code
│   └── rules/                       # Rules nạp tự động theo YAML frontmatter paths:
├── .opencode/
│   ├── opencode.json                # Cấu hình agent tiers (architect/builder/explorer) & plugin
│   ├── commands/subagent-exec.md    # Lệnh /subagent-exec cho OpenCode
│   └── plugins/foundry-gates.ts     # Hook chặn sửa linter & auto-lint cho OpenCode
├── .codex/config.toml               # Cấu hình profiles [frontier], [balanced], [fast] cho Codex CLI
├── .gemini/settings.json            # Cấu hình mặc định cho Antigravity CLI
├── rules/                           # Nguồn sự thật duy nhất (Single Source of Truth) cho 7 ngôn ngữ
├── agents/                          # 6 Subagents: spec-auditor, codebase-explorer, go/java/frontend/sql-reviewer
├── skills/                          # 10 bước + 06b-subagent-driven-execution + 11-retro-to-lint + receiving-code-review
├── scripts/                         # Shell scripts kiểm tra gate, trace coverage và linter hooks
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

### A. Claude Code
```bash
claude plugin add ./agentic-foundry
```
Chạy plan theo subagent-driven:
```text
/subagent-exec 2026-12-13-payment-retry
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
