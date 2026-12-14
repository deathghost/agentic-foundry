# Đề xuất: gộp review theo task của 06b thành một task reviewer `balanced`

- **Ngày:** 2026-12-13
- **File bị ảnh hưởng:** `model-tiers.yaml` (được bảo vệ — AGENTS.md §6; hook `protect-linter-configs` chặn agent sửa). Tech Lead tự áp dụng.
- **Trạng thái:** chờ duyệt

## Vấn đề
`step_routing.06b-subagent-driven-execution` hiện có hai reviewer cho mỗi task:
```yaml
    spec_reviewer_subagent: frontier
    quality_reviewer_subagent: balanced
```
- Mỗi task tốn một lượt `frontier` (đắt nhất) chỉ để đối chiếu diff nhỏ với dòng Owns của task, trong khi `08-exec-review` vẫn chạy `spec-auditor` (`frontier`) trên toàn nhánh.
- Hai reviewer đọc cùng một diff và cùng brief → ngữ cảnh bị nạp hai lần mỗi task.
- `skills/06b-subagent-driven-execution/SKILL.md` và AGENTS.md §3–§4 (bản mới) đã mô tả **một** task reviewer `balanced` kiểm cả spec compliance lẫn chất lượng (`references/task-reviewer-prompt.md`). `model-tiers.yaml` là nguồn duy nhất còn lệch.

## Đề xuất
```yaml
  06b-subagent-driven-execution:
    orchestrator: balanced
    implementer_subagent: balanced
    task_reviewer_subagent: balanced   # spec compliance + code quality của riêng task
    explorer_subagent: fast
```
Thêm mục cho skill mới `run-plan-loop` (orchestrator của mỗi nhịp; subagent dùng tier như 06b/08):
```yaml
  run-plan-loop:
    orchestrator: balanced
```
Đồng thời nâng `version` lên `"1.3"`.

Review spec ở mức `frontier` vẫn được giữ, chạy một lần trên toàn nhánh tại bước 08 (`08-exec-review.spec_auditor: frontier`, không đổi).

## Trade-off
- **Được:** bớt N lượt `frontier` cho plan N task; mỗi task bớt một lần nạp diff.
- **Mất:** lỗi spec tinh vi trong một task được phát hiện muộn hơn (ở bước 08 thay vì ngay sau task). Giảm thiểu: task reviewer vẫn kiểm Owns/Global Constraints, và orchestrator tự kiểm các mục "⚠️ Không kiểm được từ diff".

## Cách áp dụng
1. Sửa khối trên trong `model-tiers.yaml` bằng tay.
2. Chạy lại eval liên quan tới 06b (`python scripts/run-skill-evals.py --case eval-05 …`) trên Claude và Codex để so sánh trước/sau.
