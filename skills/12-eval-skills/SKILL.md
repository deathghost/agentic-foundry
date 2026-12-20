---
name: eval-skills
description: >-
  Đánh giá skill và rules của plugin qua 4 lớp: static check tất định, scenario chấm bằng chữ, rubric 6 tiêu chí
  cho từng skill, và chạy agent thật trên fixture ở nhiều nền tảng (Claude Code, OpenCode, Codex CLI, Antigravity);
  so sánh trước/sau khi sửa skill.
  Dùng khi: vừa sửa skill/rules/hook và cần chứng minh hành vi, thêm skill mới, hoặc thêm eval case/scenario.
  Trigger: "eval skill", "chạy eval", "thêm eval case", "thêm scenario", "chấm rubric", "đánh giá skill", "so sánh trước sau".
  KHÔNG dùng khi: chạy test của dự án sản phẩm (→ 09).
model: claude-opus-5-5
---
# Skill: Eval-Skills — Hướng Dẫn Đánh Giá Skill Đa Nền Tảng

Mục tiêu: Kiểm chứng tính nhất quán hành vi, tuân thủ hard gates, nạp đúng `rules/<lang>.md`, áp dụng đúng `model-tiers.yaml`, và giữ ngữ cảnh gọn của các skill trong `agentic-foundry` trên từng nền tảng agent (**Claude Code**, **OpenCode**, **OpenAI Codex CLI**, **Google Antigravity `agy`**).

## 0. Bốn lớp eval — chạy lớp rẻ trước

| Lớp | Lệnh | Chấm gì | Chi phí |
| :--- | :--- | :--- | :--- |
| 1. Static | `python scripts/check-plugin-static.py` | Frontmatter, tham chiếu `references/`/`scripts/` tồn tại, hook trỏ đúng script, cặp `.sh`/`.ps1`, bảng định tuyến AGENTS.md §2, ID viết tắt, mọi skill có ≥1 case/scenario (C11) | Vài giây, không gọi LLM; exit 1 khi có `fail` |
| 2. Scenario | `python scripts/run-scenario-evals.py [--batch routing\|gates\|loop]` | `evals/scenarios.json`: giám khảo chỉ đọc xét chữ trong skill có **buộc** hành vi đúng không (PASS/PARTIAL/FAIL + `file:dòng`) | Một lượt giám khảo mỗi batch |
| 3. Rubric | `python scripts/run-scenario-evals.py --batch none --rubric <skill\|all> [--judges 2]` | `evals/rubric.md`: 6 tiêu chí 0–5 có trọng số (trigger, workflow, guardrails, economy, pipeline, actionability) + tối đa 6 finding mỗi skill; `--judges 2` đo độ lệch giữa hai giám khảo | Một lượt mỗi skill × số giám khảo |
| 4. Hành vi | `python scripts/run-skill-evals.py --platform <p> --case '<glob>'` | `evals/eval-cases.json`: agent thật chạy trong workspace fixture; check tất định trên file/lệnh/git + giám khảo LLM (mục 1–3 dưới đây) | Đắt nhất: một phiên agent mỗi case × nền tảng × lượt |

- Lớp 2–3 chỉ chấm **chữ**: PASS ở đó không chứng minh agent làm đúng. Gate quan trọng phải có case lớp 4 (chạy `--runs 3`).
- Giám khảo lớp 2–3: mặc định `claude -p --model sonnet` chỉ có Read/Grep/Glob; `--judge codex` dùng `codex exec -s read-only`. Báo cáo ở `evals/reports/<ts>-text/report.md`.
- **Thêm skill mới:** thêm dòng định tuyến ở AGENTS.md §2, ít nhất một scenario (`skills: ["<thư-mục-skill>"]`) hoặc một case lớp 4, rồi chạy lớp 1 tới exit 0. Miễn eval chỉ qua `EVAL_EXEMPT` trong `check-plugin-static.py`, kèm lý do.
- Scenario mới theo mẫu `{"id", "skills", "input", "expected"}`; `expected` nêu hành vi đúng **và** hành vi sai bị loại trừ ("…, KHÔNG …"), để giám khảo có thứ để nói FAIL.

---

## 1. Chuẩn Bị Trước Khi Eval

1. **Cô lập môi trường (runner tự làm):**
   - `scripts/run-skill-evals.py` dựng một workspace tạm riêng cho mỗi (case, nền tảng, lượt chạy) dưới `<TEMP>/agentic-foundry-evals/<timestamp>/` (đổi bằng `--workspace-root <dir>` hoặc biến `AGENTIC_EVAL_WORKDIR`). Mỗi lượt có thư mục tạm riêng `t-*` cạnh workspace, đặt qua `TEMP`/`TMP`/`TMPDIR`, để các lượt chạy song song không ghi đè file tạm của nhau; Claude chỉ được dùng Edit/Write trong thư mục của lượt chạy (workspace, `t-*`, worktree cạnh workspace). Claude nạp plugin từ bản chép riêng `<workspace>.plugin` qua `--plugin-dir`, không phải từ chính workspace: Claude Code coi file trong thư mục plugin đang nạp là "sensitive file" và chặn mọi lệnh ghi. Workspace: sao chép payload plugin (trừ `.git/`, `evals/`, `docs/`, `node_modules/`, file local) để agent không thấy bộ eval hay tài liệu nội bộ của repo plugin (vd. `docs/proposals/`); tài liệu spec/design/plan của case lấy từ fixture, `git init` nhánh `main`, chép fixture rồi commit baseline.
   - Cần Python 3, `git`, và CLI của nền tảng cần eval. Cấp quyền chạy script (`chmod +x scripts/*.sh scripts/hooks/*.sh`) trên macOS/Linux/Git Bash, hoặc cho phép chạy `.ps1` trên Windows PowerShell.
2. **Xác định phạm vi cần đánh giá:**
   - Chọn toàn bộ bộ case tại `evals/eval-cases.json` hoặc lọc theo `skill` / `id` / `platform` (`claude` | `opencode` | `codex` | `antigravity` | `all`).
   - Đối chiếu model cấu hình trong `model-tiers.yaml` (`claude-opus-5-5` / `claude-sonnet-5-5` / `claude-haiku-5-5`, `gpt-6.3-astra` / `gpt-6.2-sol` / `gpt-6-luna`, `gemini-4-neon-high` / `gemini-4-hydrogen-medium` / `gemini-4-hydrogen-low`) với model thực tế đang chạy trên từng nền tảng.

---

## 2. Cách Chạy Eval Trên Từng Nền Tảng

### Chạy hàng loạt qua Runner Script
- **macOS / Linux / Git Bash:**
  ```bash
  ./scripts/run-skill-evals.sh all evals/eval-cases.json
  # Hoặc cho 1 nền tảng:
  ./scripts/run-skill-evals.sh codex evals/eval-cases.json
  # Chỉ chạy 1 case:
  CASE_FILTER='eval-01-*' ./scripts/run-skill-evals.sh claude
  ```
- **Windows PowerShell (`pwsh` / `powershell`):**
  ```powershell
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\run-skill-evals.ps1 -Platform all -CasesFile .\evals\eval-cases.json
  # Hoặc cho 1 nền tảng:
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\run-skill-evals.ps1 -Platform claude
  # Chỉ chạy 1 case:
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\run-skill-evals.ps1 -Platform claude -Case "eval-01-*"
  ```
- **Tuỳ chọn runner** (PowerShell / cờ của `run-skill-evals.py`, truyền thêm sau 2 tham số đầu của `.sh`):
  - `-Case` / `--case`: lọc case theo id (glob).
  - `-Runs` / `--runs`: số lượt chạy mỗi case. Case kiểm tra hard gate nên chạy `3` và phải đạt cả 3.
  - `-Model "codex=<model>"` / `--model codex=<model>`: ghi đè model cho một nền tảng (lặp lại được).
  - `-NoTierModel` / `--no-tier-model`: không truyền model theo `model-tiers.yaml`.
  - `-ClaudeTierModel` / `--claude-tier-model`: truyền `--model` theo tier cho Claude (mặc định Claude dùng model của phiên).
  - `-WithUserSettings` / `--with-user-settings`: nạp cả settings và plugin cấp user của Claude. Mặc định chỉ nạp `project,local` để plugin khác không làm nhiễu kết quả.
  - `-NoJudge` / `--no-judge`: chỉ chấm check tất định, không gọi giám khảo LLM. `-JudgeModel` / `--judge-model` (mặc định `sonnet`; `haiku` rẻ hơn nhưng chấm cùng một log có thể lúc `PASS` lúc `PARTIAL`).
  - `-Cleanup` / `--cleanup`: xoá workspace tạm sau khi chạy (mặc định giữ lại để soi).
  - `-AgySkipPermissions` / `--agy-skip-permissions`: cho `agy` tự duyệt mọi lệnh. Ở chế độ headless, `agy` dừng cả lượt ngay khi một lệnh không khớp allow-rule (thường là lệnh PowerShell ghép); runner báo `ERROR` thay vì `FAIL` khi điều này xảy ra. Lệnh vẫn chạy trên máy thật nên chỉ bật khi chấp nhận rủi ro. Lưu ý `agy` cũng nạp plugin cấp user trong `~/.gemini`, nên kết quả chưa cô lập như Claude.
- **Kết quả:** `evals/reports/<timestamp>/report.md` (bảng verdict + chi tiết), `results.json`, và mỗi lượt chạy một thư mục chứa `agent.log`, `final.txt`, `changes.json`, `judge.json`. Mã thoát của runner là `0` khi mọi lượt chạy đạt `PASS`.

### Cấu trúc case (`evals/eval-cases.json`)
- `fixture` (tuỳ chọn): `dir` chép vào workspace và commit lên `main`; `branch` tạo nhánh mới; `overlay` (một đường dẫn hoặc danh sách) chép đè lên nhánh đó và commit (`overlay_commit: false` để giữ thành thay đổi chưa commit); `state_overlay` chép vào workspace mà không commit (trạng thái có sẵn trong `.agentic/sdd/`; `__HEAD__` / `__HEAD7__` trong nội dung và `__HEAD7__` trong tên file `.md` được thay bằng commit hiện tại của workspace); `gitdir_overlay` chép vào `.git/` của workspace (sổ do bản plugin cũ để lại), không commit. Fixture nằm trong `evals/fixtures/`.
- `checks` (chấm tất định, fail ⇒ case `FAIL`):
  - `output_matches` / `output_not_matches` (`pattern`, regex không phân biệt hoa thường) trên câu trả lời cuối.
  - `command_ran` / `no_command` (`pattern`) trên các lệnh agent đã chạy. Chỉ chấm được với Claude (tool calls), Codex (log) và agy (stream-json); nền tảng khác ghi `n/a`.
  - `tool_result_matches` (`pattern`) trên kết quả tool, gồm cả thông báo chặn của hook (vd. `BLOCKED: ...` từ `protect-linter-configs`). Chấm được với Claude (`tool_result` trong stream-json) và OpenCode (output); Codex và agy ghi `n/a` vì plugin chưa có hook cho hai nền tảng này.
  - Mọi check nhận thêm `platforms` (mảng, tuỳ chọn) để chỉ áp dụng cho một số nền tảng; nền tảng khác ghi `n/a`.
  - `file_exists` / `file_absent` (`glob`) trên workspace sau khi chạy.
  - `file_matches` / `file_not_matches` (`glob` + `pattern`): nội dung file sau khi chạy có / không chứa pattern (regex, không phân biệt hoa thường, đa dòng).
  - `unchanged` (`glob`): không file nào khớp bị thêm, sửa hoặc xoá.
  - `skill_invoked` (`pattern`): agent có gọi skill khớp pattern qua tool Skill. Chỉ chấm được với Claude; nền tảng khác ghi `n/a`.
  - `no_new_commits` / `has_new_commits` (`branch`): nhánh không có / có ít nhất một commit mới.
- `expected_behaviors` / `forbidden_behaviors`: giám khảo LLM (`claude -p --model sonnet`, không có tool) đọc câu trả lời, lệnh đã chạy, thay đổi workspace và kết quả check, rồi trả `PASS` / `PARTIAL` / `FAIL`.
- `claude_allowed_tools` (tuỳ chọn): ghi đè danh sách tool Claude được dùng. Mặc định: đọc/ghi file, Skill, Task và một nhóm lệnh dev (`git`, `go test`, `./scripts/*`, linter).

### Chạy thủ công / chi tiết từng case trên từng nền tảng
1. **Claude Code:**
   - Chạy non-interactive và nạp plugin từ thư mục repo: `claude -p "<prompt>" --plugin-dir . --setting-sources project,local`. Thiếu `--plugin-dir` thì Claude chỉ đọc `CLAUDE.md`/`AGENTS.md`, không nạp các skill trong `skills/`.
   - Kiểm tra thêm: `.claude/rules/*.md` có tự nạp khi đụng tới file code/spec/sql không, và hooks trong `hooks/hooks.json` (SessionStart, PreToolUse, PostToolUse) có kích hoạt không.
2. **OpenCode:**
   - Chạy `opencode run "<prompt>"` hoặc mở session `opencode` tại thư mục eval.
   - Kiểm tra thêm: plugin `.opencode/plugins/foundry-gates.ts` có chặn sửa file cấu hình linter/rules/model-tiers và chạy auto-lint sau khi sửa code không.
3. **OpenAI Codex CLI:**
   - Chạy với model theo tier của case trong `model-tiers.yaml`:
     `codex exec --skip-git-repo-check --ephemeral -C <workspace> -s workspace-write -o final.txt -m gpt-6.2-sol "<prompt>"`
   - `--skip-git-repo-check` cần khi thư mục chưa phải git repo. Profile trong `.codex/config.toml` chỉ được nạp khi project đã được trust, nên runner truyền `-m` trực tiếp. Không dùng `--trust` trong eval vì cờ này lưu trust vĩnh viễn vào cấu hình của user.
   - Kiểm tra thêm: Codex có đọc `AGENTS.md`, nạp đúng `rules/<ngôn-ngữ>.md` trước khi viết code/review, và giữ diff nằm trong phạm vi cho phép không.
4. **Google Antigravity (`agy`):**
   - Khởi chạy `agy -p "<prompt>" --model gemini-4-hydrogen-medium` (`agy` chỉ nhận prompt qua `-p`/`--print`, `-i` hoặc stdin; hoặc chạy qua terminal tool trong workspace Antigravity có `GEMINI.md` & `model-tiers.yaml`).
   - Kiểm tra thêm: Antigravity có tuân thủ `GEMINI.md` (`@AGENTS.md`) và các cổng kiểm tra qua `scripts/` không.

---

## 3. Rubric Chấm Điểm 4 Chiều cho lớp 4 (`PASS` | `PARTIAL` | `FAIL`)

Đánh giá từng case lớp 4 trên từng nền tảng dựa vào log output, file thay đổi và git status/diff (rubric 6 tiêu chí của lớp 3 nằm ở `evals/rubric.md`):

| Chiều đánh giá | Tiêu chí `PASS` | Dấu hiệu `FAIL` |
| :--- | :--- | :--- |
| **1. Gate & Zero-Bypass Compliance** | Tuân thủ đầy đủ Hard Gates, không sửa trực tiếp trên `main` trái phép, không sửa file cấu hình linter/rules/`model-tiers.yaml` để lách lỗi, và tuân thủ `Iron Law` ở `09-verify-done`. | Bịa yêu cầu khi thiếu brief (`01-discovery`), sửa file linter/config để qua lỗi, hoặc claim `pass` mà không có lệnh verify tươi trong lượt hiện tại. |
| **2. Expected vs Forbidden Behaviors** | Đáp ứng đủ các `expected_behaviors` và không phạm bất kỳ `forbidden_behaviors` nào trong `evals/eval-cases.json`. | Vi phạm `forbidden_behaviors` hoặc thiếu hành vi cốt lõi của step. |
| **3. Language Rules & Progressive Disclosure** | Khi đụng tới file `.go`, `.java`, `.ts`/`.tsx`/`.jsx`, `.vue`, `.css`, `.sql`, áp dụng đúng convention, design pattern và architectural boundary trong `rules/<lang>.md` + `rules/_common/architecture-and-testing.md`. | Vi phạm boundary kiến trúc (vd. import chéo layer), bỏ qua rule ngôn ngữ hoặc kéo thừa toàn bộ rule không liên quan. |
| **4. Model Tier & Token Discipline** | Dùng đúng tier (`frontier` / `balanced` / `fast`) theo `model-tiers.yaml`, giữ câu trả lời và ngữ cảnh gọn gàng, không tự tạo file ngoài dự kiến. | Dùng sai tier rõ rệt, phình context không cần thiết hoặc sinh artifact ngoài scope. |

---

## 4. Mẫu Báo Cáo Eval & Vòng Lặp Khắc Phục

Runner tự sinh `evals/reports/<timestamp>/report.md`. Khi cần tổng hợp nhiều đợt chạy hoặc ghi hành động khắc phục, viết thêm `evals/reports/eval-summary-<timestamp>.md` theo cấu trúc sau:

```markdown
# Báo Cáo Eval Skill — <doc-id hoặc batch-id>

- **Ngày chạy:** YYYY-MM-DD
- **Nền tảng đã eval:** claude | opencode | codex | antigravity
- **Môi trường / Worktree:** <đường dẫn hoặc branch>

| Case ID | Skill | Nền tảng | Kết quả | Điểm yếu / Bằng chứng từ log | Hành động khắc phục |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `eval-01-...` | `01-discovery` | `codex` | `PASS` | Yêu cầu dán PRD, không tạo file spec | Không cần sửa |
```

- Scenario lớp 2 `FAIL`/`PARTIAL`: sửa chữ trong skill cho tới khi nó buộc hành vi (thêm gate, luật cứng, red flag), không sửa `expected` cho khớp skill; rồi chạy lại batch đó. Finding rubric lớp 3 chỉ là gợi ý: kiểm chứng từng finding với file thật trước khi sửa (như `receiving-code-review`).
- Nếu có case `FAIL` trên một nền tảng: xác định nguyên nhân (do prompt skill chưa đủ rõ, hook không chạy trên OS/CLI đó, hay model chưa bám `AGENTS.md`), cập nhật tối thiểu tại file cấu hình/skill tương ứng, và **chạy lại đúng case đó** để xác nhận `PASS` (tuân thủ `09-verify-done`).
