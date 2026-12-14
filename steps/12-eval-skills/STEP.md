---
id: 12-eval-skills
name: Eval Skills Assessment
description: Đánh giá chất lượng, độ chính xác kích hoạt (trigger/non-trigger), độ bám ground truth và mức tiêu thụ token của skill trên Claude, OpenCode, Codex và Antigravity trước khi ship.
inputs:
  - skill_name: Tên skill cần đánh giá (ví dụ `code-reviewer`)
  - iteration: Nhãn vòng lặp chạy (mặc định `iteration-1`)
  - runtimes: Danh sách runtime mục tiêu (`claude,opencode,codex,antigravity`)
  - modes: Chế độ đối chứng (`with_skill,without_skill`)
outputs:
  - evals/workspace/<iteration>/**/trace.json
  - evals/workspace/<iteration>/**/eval_result.json
  - evals/workspace/<iteration>/summary.json
  - evals/workspace/<iteration>/comparison_summary.csv
---

# Step 12: Eval Skills Assessment

Mục tiêu của bước này là kiểm chứng khách quan rằng skill thực sự cải thiện kết quả so với `without_skill`, không bịa lỗi trên fixture bẫy (`clean-circuit-breaker.go`, `empty-diff.patch`, `corrupt-patch.txt`) hoặc prompt sai phạm vi, và giữ mức token/bước hợp lý theo `model-tiers.yaml`.

## Nguyên tắc bắt buộc
1. **Không sửa fixture bất biến trong `evals/fixtures/`** khi đang tối ưu `SKILL.md` hay rule—chỉ thêm fixture mới khi có tình huống/bug thực tế mới được xác nhận.
2. **Cô lập từng run** (`<runtime>/<mode>/<case_id>/work`) để tránh lẫn file tạm, git state hoặc ngữ cảnh chéo.
3. **Đối chứng `with_skill` vs `without_skill`** trên cùng bộ test case và cùng tier model cấu hình trong `model-tiers.yaml`.
4. **Dùng đúng script theo nền tảng:** chạy `evals/runners/run_evals.sh` trên macOS/Linux và `pwsh -File evals/runners/run_evals.ps1` trên Windows.

## Quy trình thực thi

### 12.1 Chuẩn bị workspace & model tier
- Đọc cấu hình tier từ `model-tiers.yaml` cho runtime đang test và cho judge đánh giá (`eval_judge` nếu có).
- Xác nhận `evals/evals.json`, `evals/ground-truth.json` và `evals/fixtures/` đã tồn tại.
- Nếu chạy số lượng lớn case hoặc nhiều runtime, có thể chia batch theo `(runtime, mode)` qua subagent (`steps/06b-subagent-driven`) với từng subagent chỉ phụ trách một workspace riêng biệt.

### 12.2 Chạy bộ eval đa runtime
- **macOS / Linux:**
  ```bash
  bash evals/runners/run_evals.sh "<iteration>" "<skill_name>" "<runtimes>" "<modes>"
  ```
- **Windows (`pwsh`):**
  ```powershell
  pwsh -File evals/runners/run_evals.ps1 -Iteration "<iteration>" -SkillName "<skill_name>" -Runtimes "<runtimes>" -Modes "<modes>"
  ```

### 12.3 Chuẩn hóa trace & chấm điểm bằng DeepEval + Rubric
- Chuẩn hóa log/output của từng runtime (`claude`, `opencode`, `codex`, `antigravity`) về `UnifiedRunTrace` (`trace.json`) qua `evals/harness/adapters.py`.
- Chạy `pytest evals/harness/test_skill_evals.py` để chấm:
  - Trigger / non-trigger determinism (`should_trigger`)
  - `TaskCompletionMetric`, `ToolCorrectnessMetric`, `StepEfficiencyMetric`
  - `Skill Quality Rubric` (thang 1–5 chuẩn hóa sang 0–1 qua `GEval`) đối chiếu với `evals/ground-truth.json`.

### 12.4 Tổng hợp báo cáo & quyết định release gate
- Chạy `evals/harness/summarize_results.py` để sinh bảng so sánh `with_skill` vs `without_skill`, pass rate, điểm rubric và token.
- Kiểm tra các điều kiện đạt chuẩn trước khi chuyển sang bước đóng gói/release:
  - Không kích hoạt nhầm (`skill_triggered: false`) ở các case non-trigger.
  - Không sinh finding giả trên `clean-circuit-breaker.go`, `empty-diff.patch` hoặc `corrupt-patch.txt`.
  - Pass rate và điểm rubric của `with_skill` không kém `without_skill` ở các case trọng yếu, và mức tăng token (nếu có) tương xứng với chất lượng đầu ra.
  - Nếu có case fail, mở `trace.json`, `stderr.log` và `eval_result.json` để phân loại gốc rễ (mô tả/hướng dẫn trong `SKILL.md`, prompt fixture, hay adapter/sandbox của runtime) trước khi chạy `iteration-2`.
