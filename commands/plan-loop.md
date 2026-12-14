---
description: Chạy một nhịp của vòng thực thi plan tự động (06b → 07 → 08 → 09, dừng trước ship). Dùng với /loop để chạy theo lịch.
argument-hint: <doc-id> [--resume]
---
Dùng skill `run-plan-loop` (file `skills/run-plan-loop/SKILL.md` trong PLUGIN_ROOT) để chạy đúng MỘT nhịp cho: `$ARGUMENTS`.

- Mỗi nhịp kiểm lại gate (3 tài liệu ready, không ở main, working tree sạch, HEAD khớp, ngân sách) trước khi làm.
- Không đổi status tài liệu, không ship/push/merge, không chờ user trả lời giữa nhịp: câu hỏi ghi vào `loop-report.md` và dừng loop.
- Ghi rõ model khi dispatch subagent theo `model-tiers.yaml`.

Chạy theo lịch: `/loop 30m /plan-loop <doc-id>`. Khi nhịp báo `done` hoặc `stopped`, dừng lịch.
