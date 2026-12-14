---
description: Chạy một nhịp của vòng thực thi plan tự động (06b → 07 → 08 → 09, dừng trước ship).
argument-hint: <doc-id> [--resume]
---
Hãy đọc và thực thi nghiêm ngặt `skills/run-plan-loop/SKILL.md` cho đúng MỘT nhịp với tham số: `$ARGUMENTS`.

Mỗi nhịp kiểm lại gate (3 tài liệu ready, không ở main, working tree sạch, HEAD khớp, ngân sách) trước khi làm. Không đổi status tài liệu, không ship/push/merge, không chờ user trả lời giữa nhịp: câu hỏi ghi vào `loop-report.md` và dừng loop. Chạy theo lịch bằng cron: `opencode run "/plan-loop <doc-id>"` trong worktree.
