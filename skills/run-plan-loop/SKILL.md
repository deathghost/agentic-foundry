---
name: run-plan-loop
description: >-
  Chạy MỘT nhịp (tick) của vòng thực thi plan tự động: tiếp tục từ sổ tiến độ, làm một phần việc có giới hạn
  qua 06b → 07 → 08 → 09, ghi trạng thái ra đĩa rồi thoát; nhịp sau do /loop hoặc cron gọi lại. Có điều kiện dừng cứng
  (số nhịp, số dispatch, giới hạn vòng sửa, không tiến triển, gate đổi) và luôn dừng ở báo cáo 09 — không ship,
  không merge, không đổi status tài liệu. Dùng khi: plan đã ready và user muốn chạy không cần ngồi canh, qua nhiều
  phiên hoặc qua đêm. Trigger: "/plan-loop", "plan loop", "chạy plan tự động", "chạy qua đêm", "loop plan",
  "tiếp tục loop", "resume loop". KHÔNG dùng khi: muốn theo dõi và trả lời từng bước (→ 06b), plan chưa ready (→ 05),
  ship/merge (→ 10).
model: claude-sonnet-5-5
---
# Run-Plan-Loop — Một nhịp của vòng thực thi plan

Skill này là **thân vòng lặp**: mỗi lần gọi chạy đúng một nhịp rồi thoát. Lịch chạy do `/loop` (Claude Code) hoặc cron/Task Scheduler lo. Giữa các nhịp mô hình không nhớ gì — mọi trạng thái nằm trên đĩa. Hợp đồng, mẫu file trạng thái và lệnh lên lịch: `references/loop-contract.md`.

**Không bao giờ, ở bất kỳ nhịp nào:** đổi `status` của spec/tech-design/plan; chạy `10-ship`; push, merge, mở PR/MR; sửa config linter/rules/`model-tiers.yaml`/hooks; tự nới giới hạn trong `loop.md`; hỏi user giữa nhịp rồi chờ (không ai trả lời) — câu hỏi ghi vào báo cáo và **dừng loop**.

## 1. Định vị (mỗi nhịp)
1. `<doc-id>` từ tham số. Tìm worktree của nhánh `feature/<doc-id>`: `git worktree list --porcelain`. Không có worktree nhưng nhánh hiện tại là `feature/<doc-id>` → dùng checkout hiện tại.
2. Chưa có nhánh nào: chỉ nhịp đầu tiên (chưa có `loop.md`) được tạo worktree theo `06-exec-plan` §2. Các nhịp sau → DỪNG (`gate: mất worktree`).
3. Chuyển vào worktree. `SDD=.agentic/sdd/<doc-id>` ở root worktree. Chưa có `.agentic/sdd/.gitignore` → tạo trước, nội dung một dòng `*`: thư mục tự ẩn khỏi git, không bị commit và không làm bẩn cây. Không ghi vào `.git/` (Claude Code và sandbox của Codex chặn).
4. Còn trạng thái cũ ở `$(git rev-parse --git-dir)/agentic-sdd/<doc-id>/` mà `$SDD` chưa có `loop.md` → chép `loop.md`, `loop-log.md`, `progress.md` sang `$SDD` rồi mới chạy tiếp, để giữ bộ đếm và giới hạn; không coi là nhịp đầu. `loop.lock` cũ còn hạn thì vẫn tính là đang khóa.

## 2. Khóa
`$SDD/loop.lock` tồn tại và mới hơn 2 giờ → in "nhịp khác đang chạy" và thoát, không làm gì. Cũ hơn → ghi chú vào log rồi chiếm khóa. Ghi thời điểm vào `loop.lock`; xóa khóa ở cuối nhịp, kể cả khi dừng.

## 3. Đọc trạng thái
- Chưa có `$SDD/loop.md` → nhịp đầu: tạo từ mẫu trong `references/loop-contract.md` (giới hạn mặc định, `status: running`, `phase: execute`).
- `status: done` hoặc `status: stopped` → in `stop_reason` + đường dẫn `loop-report.md`, xóa khóa, thoát. Chỉ chạy tiếp khi user gọi với `--resume` (user đã xử lý lý do dừng): đặt `status: running`, xóa `stop_reason`, ghi log "resumed by user", giữ nguyên bộ đếm.
- Đọc `$SDD/progress.md` (sổ của 06b) và `$SDD/loop-log.md`. Tin sổ và `git log`, không tin trí nhớ.

## 4. Gate (mỗi nhịp — gate sai → DỪNG với lý do)
| Kiểm tra | Lý do dừng |
|---|---|
| Spec, tech-design, plan cùng doc-id đều `status: ready` | `gate: <file> không còn ready` |
| Nhánh hiện tại không phải `main`/`master` | `gate: đang ở main` |
| `git status --porcelain -- . ':!.agentic'` sạch (file trạng thái của loop dưới `.agentic/` không tính) | `gate: có thay đổi chưa commit ngoài loop` (có thể user đang sửa — không đụng vào) |
| `HEAD` khớp `last_head` trong `loop.md` (trừ nhịp đầu) | `gate: HEAD đổi ngoài loop` |
| `ticks < maxTicks` và `dispatches < maxDispatches` | `budget: …` |

## 5. Làm việc theo `phase` — mỗi nhịp một phần có giới hạn
- **execute** — chạy vòng task của `06b-subagent-driven-execution` cho tối đa `maxTasksPerTick` task chưa `complete`, đủ BASE SHA, file brief/report, task reviewer và **giới hạn vòng sửa** (`skills/08-exec-review/references/fix-loop-limits.md`). Nhịp đầu chạy bước "Rà plan trước khi chạy" của 06b: có điểm cần hỏi → DỪNG (`needs-human`). Hết task → `phase: gen-steps` nếu có `.feature` mang `@BR-<SLUG>-`, ngược lại `phase: review`.
- **gen-steps** — chạy `07-gen-steps`. Scenario fail vì hành vi sai → DỪNG (`needs-human: lỗi hiện thực ở <scenario>`). Đạt → `phase: review`.
- **review** — một vòng `08-exec-review` toàn nhánh (lần đầu BASE = merge-base; vòng sau BASE = `last_review_head`). Sạch → `phase: verify`. Có Critical/Important → một subagent fix nhận toàn bộ danh sách (tính vào `dispatches` và số lần sửa của từng dấu vân tay), tăng `reviewRounds`, ở lại `phase: review` cho nhịp sau. Hết giới hạn hoặc không tiến triển → DỪNG (`no-progress: …`). Finding mâu thuẫn plan/spec → DỪNG (`needs-human`).
- **verify** — chạy `09-verify-done` (chỉ đọc). Tất cả exit 0 → `status: done`. Có lệnh fail → `verifyCycles + 1`; vượt `maxVerifyCycles` → DỪNG (`no-progress: verify`); ngược lại dispatch fix với danh sách lệnh fail rồi `phase: review` (đi lại 06 → 08 → 09, không verify thẳng sau khi sửa).

Implementer trả `NEEDS_CONTEXT`, hoặc bất kỳ chỗ nào skill con bảo "hỏi user" → DỪNG (`needs-human: <câu hỏi>`). Lệnh không chạy được (thiếu tool, sandbox) → DỪNG (`env: <lệnh>`), không ghi là đạt.

## 6. Kết thúc nhịp (luôn làm, kể cả khi dừng)
1. Cập nhật `loop.md`: bộ đếm (`ticks + 1`, `dispatches`), `phase`, `last_head=$(git rev-parse HEAD)`, `last_review_head` nếu vừa review, `status`, `stop_reason`.
2. Append một dòng vào `$SDD/loop-log.md` theo mẫu.
3. `status` thành `done` hoặc `stopped` → viết `$SDD/loop-report.md` theo mẫu: việc đã xong, commit, kết quả review, bảng verify, lý do dừng + phần "Báo user khi dừng" của fix-loop-limits, bước tiếp theo cho user (xem lại nhánh, tự chạy `10-ship`).
4. Xóa `loop.lock`.
5. In báo cáo ngắn: phase trước → sau, việc đã làm, bộ đếm/giới hạn, `status`. Khi `done`/`stopped` nói rõ: **"Loop đã kết thúc — dừng lịch chạy"** (Claude `/loop` tự lên lịch: không hẹn nhịp tiếp; cron: user gỡ lịch, các nhịp sau tự thoát ngay ở bước 3).

## Red flags
- Làm hết plan trong một nhịp, bỏ qua `maxTasksPerTick`.
- Đếm số lần thử từ trí nhớ thay vì sổ.
- "Tiện tay" chạy 10-ship, push, hoặc đổi status sang ready/completed khi verify đạt.
- Sửa file khi working tree có thay đổi không do loop tạo.
- Chờ user trả lời giữa nhịp.
