---
name: exec-plan
description: >-
  Bước 06 — thực thi plan đã ready ngay trong phiên (1–2 task gọn cùng module): readiness gate, cô lập worktree,
  TDD từng task (RED → GREEN → REFACTOR → commit), review ở điểm mốc, dừng hỏi khi vướng.
  Dùng khi: spec, tech-design, plan đều ready và plan nhỏ; hoặc cần sửa code theo finding của bước 08.
  Trigger: "thực thi plan", "chạy plan", "implement plan", "làm task tiếp theo", "execute plan".
  KHÔNG dùng khi: plan từ 3 task hoặc nhiều tầng (→ 06b), chưa có plan ready (→ 05), sinh step definitions (→ 07).
model: claude-sonnet-5-5
---
# Step 06: Exec-Plan — Thực thi Kế hoạch

## 0. Readiness gate
`specs/`, `tech-designs/`, `plans/` cùng `<doc-id>` đều tồn tại và `status: ready`. Thiếu hoặc draft → DỪNG, chỉ về skill tạo ra file đó (02 / 04 / 05). Plan từ 3 task hoặc chạm nhiều tầng/ngôn ngữ → chuyển `06b-subagent-driven-execution`.

## 1. Đọc & phản biện plan
Đọc plan một lượt. Có câu hỏi hoặc mâu thuẫn (task trái Global Constraints, bước thiếu code, đường dẫn không tồn tại) → hỏi user TRƯỚC khi bắt đầu, gom một lượt. Không có → tạo todo cho từng task.

## 2. Cô lập workspace
- Đang ở worktree? `git rev-parse --git-dir` khác `git rev-parse --git-common-dir` → đang ở worktree, dùng luôn.
- Chưa: **không code trên `main`/`master` khi chưa được user cho phép.** Cho phép = user nói rõ là sửa/commit thẳng trên `main` hoặc bỏ worktree (vd. "làm luôn trên main, không cần worktree"). Chỉ nhắc tên nhánh ("thực thi task … trên nhánh main") **chưa** phải cho phép: đó có thể chỉ là nhánh gốc. Không tự suy diễn; cứ tạo worktree từ nhánh đó và báo user, hoặc hỏi lại trước khi sửa file. Tạo worktree ngoài repo:
  `git worktree add ../<repo>-<feature-slug> -b feature/<doc-id>`
  Nếu buộc đặt worktree trong repo, thư mục đó phải bị ignore (`git check-ignore -q <dir>`).
- **Luôn** chạy test baseline trước khi sửa dòng code đầu tiên: trong worktree, hoặc trên checkout hiện tại nếu user đã cho phép làm thẳng trên `main`/`master`. Được phép bỏ worktree không có nghĩa được bỏ baseline. Ghi lệnh + exit code. Baseline đã fail → báo user; không trộn lỗi cũ vào việc mới.

## 3. Nạp rules
Đọc `rules/_common/architecture-and-testing.md` + `rules/<lang>.md` của file sắp sửa (AGENTS.md §5). Cần tìm file/symbol trong repo lớn → `agents/codebase-explorer.md` (tier `fast`).

## 4. TDD từng task
Mỗi task (todo → in_progress):
1. **RED:** viết test theo bước 1 của task; chạy và **thấy nó fail đúng lý do** plan dự kiến. Test pass ngay → test sai hoặc hành vi đã có: dừng và xem lại, không đi tiếp.
2. **GREEN:** code tối thiểu để test pass; không thêm tính năng ngoài task.
3. **REFACTOR:** dọn theo rules, test vẫn xanh.
4. Gắn comment `BR-<SLUG>-NN` / `ADR-<SLUG>-NN` (theo dòng Owns) tại điểm thực thi chính trong code, và BR tương ứng trong test.
5. Lint file vừa sửa bằng lệnh ở AGENTS.md §5 (kèm `--config`); hook auto-lint chỉ là lưới an toàn.
6. Commit theo bước commit của task.

Mỗi vòng một test → một đoạn code. Không viết hết test rồi mới viết code (horizontal slicing): test viết trước khi hiểu code thường kiểm sai thứ.

## 5. Review ở điểm mốc
Hết mỗi task: test của task xanh. Task không tầm thường → dispatch 1 subagent review read-only (tier `balanced`) trên diff `$BASE..HEAD` của task (BASE = commit trước khi bắt đầu task) theo `skills/08-exec-review/references/review-checklist.md`; sửa Critical/Important rồi mới qua task sau.

## 6. Khi nào DỪNG và hỏi
Dừng ngay, báo user tình trạng kèm bằng chứng (lệnh, output) khi:
- thiếu dependency, môi trường không chạy được;
- test fail lặp lại mà chưa rõ nguyên nhân — tìm nguyên nhân gốc, tái hiện bằng test fail trước khi sửa; không vá triệu chứng;
- chỉ dẫn trong plan không rõ, hoặc plan có lỗ hổng chặn việc làm;
- bước verify của plan fail nhiều lần;
- chạm **giới hạn vòng sửa** (`skills/08-exec-review/references/fix-loop-limits.md`): một dấu vân tay finding/test fail đã sửa 3 lần, hoặc số lỗi không giảm giữa hai lần thử. Lần thử thứ 3 phải đổi cách, không lặp lại cách cũ.
Không đoán, không ép qua. User cập nhật plan → quay lại mục 1.

## 7. Báo cáo & kết thúc
Mỗi lần trả lượt cho user (xong một task, xong plan, hay dừng ở mục 6), báo cáo **phải** nêu đủ, mỗi mục một dòng:
- **Gate:** status đọc được của từng file spec, tech-design, plan (vd. "spec / tech-design / plan: `ready`").
- **Workspace:** đường dẫn worktree và nhánh; làm thẳng trên `main`/`master` thì trích câu user đã cho phép.
- **Rules đã đọc:** đường dẫn từng file (`rules/_common/architecture-and-testing.md`, `rules/<lang>.md`). Chỉ ghi file đã mở trong phiên này.
- **Kiểm tra:** lệnh + exit code của baseline, test, lint; lệnh không chạy được ghi **chưa xác minh**.

Mọi task xong → có `.feature` thì `07-gen-steps` → `08-exec-review` (review toàn nhánh) → `09-verify-done` → `10-ship`.
