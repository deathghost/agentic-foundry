---
name: subagent-driven-execution
description: >-
  Bước 06B — thực thi plan nhiều task: mỗi task giao 1 implementer subagent ngữ cảnh mới (balanced), rồi 1 task reviewer
  (balanced) kiểm cả spec lẫn chất lượng; orchestrator điều phối qua file brief/report và sổ tiến độ để giữ ngữ cảnh nhỏ
  và không mất tiến độ khi bị nén ngữ cảnh. Dùng khi: plan ready từ 3 task hoặc chạm nhiều tầng/ngôn ngữ.
  Trigger: "/subagent-exec", "subagent-driven", "chạy plan bằng subagent", "dispatch implementer từng task".
  KHÔNG dùng khi: plan 1–2 task gọn (→ 06), chưa có plan ready (→ 05).
model: claude-sonnet-5-5
---
# Step 06B: Subagent-Driven Execution

Mục tiêu: ngữ cảnh orchestrator dưới 40K token và không làm lại việc đã xong sau khi bị nén ngữ cảnh. Bạn (orchestrator, `balanced`) **không tự viết code task**: chỉ chuẩn bị brief, dispatch, đọc trạng thái, cập nhật sổ.

## Vai trò (ghi rõ model khi dispatch — bỏ trống thì subagent dùng model đắt của phiên)
| Vai trò | Tier | Ghi chú |
|---|---|---|
| Implementer | `balanced` | Task mà plan đã có đủ code, chỉ cần chép + chạy test → có thể dùng `fast` |
| Task reviewer | `balanced` | Một reviewer kiểm cả spec compliance lẫn code quality của riêng task |
| Explorer | `fast` | `agents/codebase-explorer.md`, khi plan chưa chỉ rõ file |
| Review toàn nhánh | — | `08-exec-review` sau khi hết plan (`spec-auditor` ở `frontier`) |

## 0. Chuẩn bị
1. **Gate:** 3 tài liệu cùng doc-id đều ready; đang ở worktree riêng (cách tạo như `06-exec-plan` §2).
2. **Thư mục làm việc ngoài git:** `SDD="$(git rev-parse --git-dir)/agentic-sdd/<doc-id>"`, rồi `mkdir -p "$SDD"`. Thư mục này nằm trong git dir riêng của worktree: không bị commit, không bị `git clean` xóa. Sandbox chặn ghi vào `.git` → ghi vào `.agentic/sdd/<doc-id>`. Khi đó **đọc sổ ở cả hai nơi** (git dir trước, `.agentic/sdd` sau) và coi là một sổ, để không mất các lần thử đã ghi. File chưa track dưới `.agentic/` là trạng thái của workflow, không phải thay đổi của code; nếu `.agentic/` chưa có trong `.gitignore`, nhắc user thêm (không tự commit thay đổi `.gitignore` giữa task).
3. **Sổ tiến độ:** `cat "$SDD/progress.md"`. Task ghi `complete` là XONG — không dispatch lại; tiếp tục từ task đầu tiên chưa complete. Sau khi nén ngữ cảnh, tin sổ và `git log`, không tin trí nhớ.
4. Đọc plan một lần; chép **nguyên văn** mục Global Constraints vào `$SDD/constraints.md`.
5. **Rà plan trước khi chạy:** task mâu thuẫn nhau hoặc với Global Constraints, hay plan bắt làm điều mà review sẽ coi là lỗi (test không assert, code lặp nguyên khối) → gom thành **một** câu hỏi cho user trước Task 1, mỗi điểm kèm đoạn plan liên quan. Sạch → bắt đầu, không cần bình luận.

## 1. Vòng lặp cho mỗi task N
1. `BASE=$(git rev-parse HEAD)` — ghi lại TRƯỚC khi dispatch. Về sau không dùng `HEAD~1`: một task có thể có nhiều commit.
2. Chép nguyên văn Task N từ plan vào `$SDD/task-N-brief.md`.
3. Dispatch implementer với `references/implementer-prompt.md`. Prompt chỉ gồm: 1 dòng vị trí task trong dự án; đường dẫn brief ("đọc trước — đây là yêu cầu, dùng nguyên giá trị trong đó"); đường dẫn `constraints.md`; rules cần đọc; interface/quyết định từ task trước mà brief không biết; cách bạn hiểu chỗ mơ hồ; đường dẫn report `$SDD/task-N-report.md`. Không dán tóm tắt các task trước.
4. Xử lý trạng thái implementer trả về:
   - **DONE** → bước 5.
   - **DONE_WITH_CONCERNS** → đọc concern. Về tính đúng/phạm vi → xử lý trước khi review; chỉ là nhận xét → ghi lại, đi review.
   - **NEEDS_CONTEXT** → bổ sung đúng thông tin thiếu, dispatch lại.
   - **BLOCKED** → thiếu ngữ cảnh: bổ sung; cần suy luận nhiều hơn: dispatch lại với tier cao hơn; task quá lớn: tách nhỏ; lỗi chưa rõ nguyên nhân: tìm nguyên nhân gốc (tái hiện bằng test fail) trước khi đi tiếp; plan sai: báo user. Không bắt cùng model thử lại y nguyên.
5. Gói review (không đưa vào ngữ cảnh của bạn): `{ git log --oneline $BASE..HEAD; git diff --stat $BASE..HEAD; git diff $BASE..HEAD; } > "$SDD/task-N-review.diff"`.
6. Dispatch task reviewer với `references/task-reviewer-prompt.md`, truyền 3 đường dẫn (brief, report, gói review) + `constraints.md`. Không dặn reviewer bỏ qua hay hạ mức finding nào; không bắt reviewer chạy lại test mà report đã có bằng chứng.
7. Xử lý kết quả review:
   - **Critical/Important** → dispatch fix (implementer, cùng brief + danh sách finding; fix phải chạy lại test phủ phần sửa và ghi kết quả vào report) → review lại. Mỗi lần fix ghi `fix <n>/3 | <dấu vân tay> | …` vào sổ và áp dụng **Giới hạn vòng sửa** bên dưới.
   - **⚠️ Không kiểm được từ diff** → bạn tự kiểm bằng plan và ngữ cảnh liên task; là lỗ hổng thật → coi như review fail.
   - **Finding mâu thuẫn với chữ trong plan** → user quyết; không tự bỏ finding, không tự sửa ngược plan.
   - **Minor** → ghi vào sổ để review cuối phân loại.
8. Sạch → append vào sổ: `Task N: complete (commits <base7>..<head7>, review clean)`, cập nhật todo.

## Giới hạn vòng sửa (bắt buộc)
Theo `skills/08-exec-review/references/fix-loop-limits.md`. Tóm tắt:
- Mỗi dấu vân tay finding (`file | BR/ADR/rule | vấn đề`, không dùng số dòng) sửa tối đa **3 lần**; mỗi task tối đa **3 vòng review**; implementer BLOCKED **2 lần** cho cùng task → DỪNG task.
- **Không tiến triển** → dừng sớm: cùng dấu vân tay quay lại sau khi báo đã sửa, hoặc số Critical + Important không giảm giữa hai vòng.
- Lần thứ 3 phải đổi cách (thêm ngữ cảnh, tìm nguyên nhân gốc, tier cao hơn), không lặp lại cách cũ.
- Đếm số lần thử từ sổ `$SDD/progress.md`, không từ trí nhớ.
- Khi dừng: ghi `Task N: stopped (<lý do>)` vào sổ, báo user theo mục "Báo user khi dừng". Task phụ thuộc task này cũng dừng; task độc lập được làm tiếp nếu user đồng ý.

## 2. Kết thúc plan
Mọi task complete → có `.feature` thì `07-gen-steps` → `08-exec-review` toàn nhánh (BASE = merge-base với nhánh gốc), kèm danh sách Minor trong sổ → `09-verify-done` → `10-ship`. Finding của review cuối → một subagent fix nhận toàn bộ danh sách, không mỗi finding một subagent.

## Red flags
- Tự viết code task trong ngữ cảnh orchestrator.
- Dispatch lại task đã `complete` trong sổ.
- Dùng `HEAD~1` làm base.
- Dán diff/report vào prompt thay vì truyền đường dẫn file.
- Bỏ trống model khi dispatch.
- Tin báo cáo "xong" khi report không có lệnh test + output.
- Dispatch fix lần thứ 4 cho cùng một dấu vân tay, hoặc lặp lại đúng cách sửa đã thất bại.
