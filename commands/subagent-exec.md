---
description: Chạy implementation plan (Bước 06B) theo chế độ Subagent-Driven Execution với phân tầng model tối ưu token.
argument-hint: <doc-id>
---
Dùng skill `subagent-driven-execution` (file `skills/06b-subagent-driven-execution/SKILL.md` trong PLUGIN_ROOT) cho `<doc-id>`: `$ARGUMENTS`.

Bắt buộc qua Readiness Gate (3 docs `specs`, `tech-designs`, `plans` đều `status: ready`) và cô lập workspace bằng git worktree trước khi dispatch implementer subagent đầu tiên. Chọn model cho từng subagent theo `model-tiers.yaml`.
