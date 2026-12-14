# Hướng Dẫn Đánh Giá Skill (`12-eval-skills`) trong `agentic-foundry`

Tài liệu này hướng dẫn cách thiết lập, chạy và đọc kết quả đánh giá skill cho **Claude Code**, **OpenCode**, **Codex CLI** và **Antigravity (`agy`)** bằng bộ eval tích hợp trong `agentic-foundry` (kết hợp **DeepEval**, **Skill Quality Rubric** và **UnifiedRunTrace**).

---

## 1. Cấu trúc thư mục liên quan

```text
agentic-foundry/
├── model-tiers.yaml               # Tier model cho từng runtime & judge
├── steps/
│   ├── 06b-subagent-driven/       # Thực thi song song/cô lập theo batch nếu cần
│   └── 12-eval-skills/
│       └── STEP.md                # Đặc tả bước đánh giá skill
├── docs/
│   └── eval-skills.md             # Tài liệu hướng dẫn này
└── evals/
    ├── evals.json                 # Danh sách test case (trigger, non-trigger, edge, negative trap)
    ├── ground-truth.json          # Bằng chứng lỗi kỳ vọng & danh sách cấm bịa lỗi (false positive)
    ├── fixtures/                  # Dữ liệu đầu vào bất biến (do human tạo/duyệt)
    ├── harness/
    │   ├── schema.py              # Schema chung UnifiedRunTrace
    │   ├── adapters.py            # Adapter chuẩn hóa log 4 runtime
    │   ├── config_loader.py       # Đọc model tier, ngưỡng & guardrails từ model-tiers.yaml
    │   ├── test_skill_evals.py    # Bộ test DeepEval / pytest
    │   └── summarize_results.py   # Tổng hợp bảng so sánh pass rate, rubric & token
    ├── runners/
    │   ├── run_evals.sh           # Runner cho macOS / Linux
    │   └── run_evals.ps1          # Runner cho Windows (pwsh)
    └── workspace/                 # Kết quả chạy từng iteration (đã ignore trong git)
```

---

## 2. Chạy Eval trên macOS / Linux

```bash
# Chạy đầy đủ 4 runtime và cả 2 mode (with_skill, without_skill) cho iteration-1
bash evals/runners/run_evals.sh iteration-1 code-reviewer claude,opencode,codex,antigravity with_skill,without_skill

# Chỉ chạy nhanh một runtime và một mode khi debug adapter/skill
bash evals/runners/run_evals.sh iteration-1-debug code-reviewer codex with_skill
```

---

## 3. Chạy Eval trên Windows (`pwsh`)

Luôn dùng PowerShell 7+ (`pwsh`) thay vì Windows PowerShell 5.1 cũ để tránh khác biệt cú pháp và xử lý UTF-8/quote:

```powershell
# Chạy đầy đủ trên Windows
pwsh -File evals/runners/run_evals.ps1 `
  -Iteration "iteration-1" `
  -SkillName "code-reviewer" `
  -Runtimes "claude,opencode,codex,antigravity" `
  -Modes "with_skill,without_skill"

# Chỉ chạy Codex & OpenCode
pwsh -File evals/runners/run_evals.ps1 `
  -Iteration "iteration-1" `
  -SkillName "code-reviewer" `
  -Runtimes "codex,opencode" `
  -Modes "with_skill,without_skill"
```

> **Lưu ý với Codex CLI (`codex exec`):** Nếu gặp lỗi liên quan đến thư mục làm việc chưa được tin cậy (`untrusted project`), hãy thêm thư mục cha hoặc đường dẫn workspace eval vào danh sách trusted projects trong cấu hình Codex trước khi chạy batch.

---

## 4. Chạy riêng bước Chuẩn hóa Trace, DeepEval hoặc Tổng hợp

```bash
python3 evals/harness/summarize_results.py   --workspace evals/workspace/iteration-1   --evals evals/evals.json
```

File đầu ra nằm tại:
* `evals/workspace/<iteration>/summary.json`
* `evals/workspace/<iteration>/comparison_summary.csv`

---

## 5. Cách đọc kết quả & cải tiến theo từng vòng lặp (`iteration-N`)

1. **So sánh `with_skill` vs `without_skill`:** Xem `Pass Rate Delta`, `Rubric (0-1) Delta` và `Avg Tokens Delta` cho từng runtime.
2. **So sánh ngang giữa 4 runtime:** Nếu 3 runtime pass nhưng 1 runtime fail ở cùng case, kiểm tra tên file log/event trong `evals/harness/adapters.py`, cơ chế nạp skill của runtime đó, hoặc giới hạn context/sandbox.
3. **Kiểm tra false positive & non-trigger:** Bất kỳ finding nào xuất hiện trên `empty-diff.patch`, `corrupt-patch.txt`, `clean-circuit-breaker.go`, hoặc khi `should_trigger: false` đều là dấu hiệu cần siết phạm vi/điều kiện áp dụng của skill.
4. **Tạo vòng lặp mới (`iteration-2`, `iteration-3`...):** Sau khi chỉnh `SKILL.md` hoặc rule, chạy với `-Iteration "iteration-2"` để giữ nguyên lịch sử đối chiếu.
