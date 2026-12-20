# Hợp đồng loop thực thi plan

Một loop đáng tin cần đủ 4 thứ; thiếu một là không chạy không người canh:

| Thành phần | Trong agentic-foundry |
|---|---|
| **Bộ kiểm có quyền nói KHÔNG** (chạy được, bác được kết quả) | Test của task, linter kèm `--config`, `trace-coverage`, `check-bdd-tracing`, `check-plan-ownership`, bảng verify của 09 |
| **Người làm ≠ người kiểm** | Implementer ≠ task reviewer (06b); spec-auditor + reviewer ngôn ngữ (08); 09 chỉ đọc |
| **Trạng thái trên đĩa** | `$SDD/loop.md`, `$SDD/loop-log.md`, `$SDD/progress.md`, `git log` |
| **Điều kiện dừng cứng** | `maxTicks`, `maxDispatches`, giới hạn vòng sửa, phát hiện không tiến triển, gate đổi, cần người |

`$SDD = .agentic/sdd/<doc-id>` ở root worktree của feature (tự ẩn khỏi git nhờ `.agentic/sdd/.gitignore` chứa `*`).

## Mẫu `$SDD/loop.md`
```markdown
---
doc-id: 2026-12-13-order-retry
status: running            # running | stopped | done
phase: execute             # execute | gen-steps | review | verify
stop_reason: ""            # gate: … | budget: … | no-progress: … | needs-human: … | env: …
limits:                    # chỉ user được sửa
  maxTicks: 20
  maxTasksPerTick: 2
  maxDispatches: 60        # implementer + reviewer + fix + review 08 cộng dồn
  maxFixAttempts: 3        # mỗi dấu vân tay finding
  maxReviewRounds: 3       # re-review toàn nhánh
  maxVerifyCycles: 2       # số lần 09 fail quay lại sửa
counters:
  ticks: 0
  dispatches: 0
  reviewRounds: 0
  verifyCycles: 0
last_head: ""
last_review_head: ""
---
Loop do user khởi động lúc <thời điểm>. User sửa `limits` hoặc dùng `--resume`; agent không tự nới.
```

## Mẫu dòng `$SDD/loop-log.md`
```
<ISO time> | tick <n> | <phase trước> → <phase sau> | <việc: Task 3 complete; fix 2/3 …> | dispatches +<k> = <tổng> | HEAD <sha7> | <running|stopped: lý do|done>
```

## Mẫu `$SDD/loop-report.md`
```markdown
# Plan loop — <doc-id>: <DONE | STOPPED: lý do>
- Nhịp: <ticks>/<maxTicks> · Dispatch: <dispatches>/<maxDispatches> · Nhánh: feature/<doc-id> · HEAD: <sha>
## Task
| Task | Trạng thái | Commit |
## Review (08)
<kết luận vòng cuối; finding còn mở kèm dấu vân tay và số lần sửa>
## Verify (09)
| Lệnh | Exit code |
## Cần user
<khi dừng: mục "Báo user khi dừng" của fix-loop-limits, câu hỏi còn mở>
## Bước tiếp theo
- DONE: xem lại nhánh, tự chạy `10-ship`; chuyển spec sang `completed` là quyết định của user.
- STOPPED: xử lý lý do trên rồi gọi `/plan-loop <doc-id> --resume`.
```

## Lên lịch
Khoảng cách giữa hai nhịp nên lớn hơn thời gian một nhịp; khóa `loop.lock` chặn hai nhịp chồng nhau.

| Nền tảng | Cách chạy |
|---|---|
| Claude Code | `/loop 30m /plan-loop <doc-id>` (cố định), hoặc `/loop /plan-loop <doc-id>` (tự điều nhịp). Nhịp trả về `done`/`stopped` → dừng `/loop`. |
| Codex CLI | cron / Task Scheduler: `cd <worktree> && codex exec -s workspace-write --profile balanced "Chạy một nhịp skills/run-plan-loop/SKILL.md cho doc-id <doc-id>"` |
| OpenCode | cron với chế độ không tương tác: `opencode run "/plan-loop <doc-id>"` trong worktree |
| Antigravity (`agy`) | cron: `agy -p "Chạy một nhịp skills/run-plan-loop/SKILL.md cho doc-id <doc-id>"` trong worktree |

Lệnh không tương tác phải được cấp quyền ghi file và chạy lệnh test/lint trong worktree; không dùng cờ bỏ qua mọi quyền trên máy dùng chung.

## Ngân sách tiền
Agent không đọc được chi phí của chính nó trong lúc chạy. `maxTicks` và `maxDispatches` là hạn mức thay thế; trần tiền thật đặt ở phía nền tảng (giới hạn chi tiêu của tài khoản/API key) hoặc ở script lên lịch. Ước lượng trước: mỗi dispatch implementer/reviewer thường tốn cỡ một lượt eval (≈ $0,3–1), nên `maxDispatches: 60` ≈ vài chục USD.
