---
name: ship
description: >-
  Bước 10 — chốt nhánh sau khi 09-verify-done đạt: chạy lại test, đưa 4 lựa chọn (merge local / push + PR/MR /
  giữ nguyên / hủy), tạo PR/MR kèm danh sách BR và bằng chứng verify, rồi dọn worktree đúng thứ tự.
  Dùng khi: verify-done vừa đạt và cần đưa code đi tiếp hoặc dọn dẹp.
  Trigger: "tạo PR", "tạo MR", "merge", "ship", "push nhánh", "dọn worktree", "hủy nhánh", "finish branch".
  KHÔNG dùng khi: 09 chưa đạt trên đúng HEAD hiện tại (→ 09), còn finding Critical/Important (→ 08).
model: claude-haiku-5-5
---
# Step 10: Ship — Hoàn tất & Tạo PR/MR

## 1. Điều kiện (cho lựa chọn 1 và 2)
Giữ nguyên (3) và Hủy (4) không cần các điều kiện này; Hủy vẫn cần xác nhận `discard <branch>`.
- `09-verify-done` đã đạt trên **HEAD hiện tại** trong phiên này. HEAD đổi sau lần verify → chạy lại 09.
- `08-exec-review` đã chạy trên đúng HEAD này và không còn finding **Critical**/**Important** mở (xem báo cáo 08 gần nhất). Không có bằng chứng, hoặc review cũ hơn HEAD → DỪNG, quay về 08.
- Chạy lại bộ test của dự án ngay trước khi ship. Fail → DỪNG, báo user, chỉ đưa lựa chọn 3 và 4.

## 2. Xác định ngữ cảnh git
```bash
git rev-parse --git-dir; git rev-parse --git-common-dir   # khác nhau → đang ở worktree
git branch --show-current                                  # <branch>
bash <PLUGIN_ROOT>/scripts/resolve-base-sha.sh             # <base-sha>; Windows: resolve-base-sha.ps1
git status --porcelain                                     # phải sạch
```
- **Hai biến khác nhau:** `<base-branch>` là **tên** nhánh gốc (`main`/`master`; repo có cả hai hoặc không có nhánh nào → hỏi user) dùng cho checkout, merge, PR. `<base-sha>` là **commit** merge-base chỉ dùng để xem log/diff (`git log --oneline <base-sha>..<branch>`). Không bao giờ `git checkout <base-sha>` (ra detached HEAD, merge vào đó là mất).
- `<branch>` rỗng (detached HEAD) hoặc bằng `<base-branch>` → DỪNG, hỏi user; không có nhánh tính năng để ship.
- Không ở worktree (hai lệnh `rev-parse` đầu cho cùng kết quả) → bỏ các bước `git worktree remove` bên dưới.
- Còn thay đổi chưa commit → hỏi user, không tự commit.

## 3. Đưa đúng 4 lựa chọn
1. **Merge local** vào nhánh gốc.
2. **Push + tạo PR/MR**.
3. **Giữ nguyên** nhánh và worktree.
4. **Hủy** nhánh và worktree.

## 4. Thực hiện
**1 — Merge local:** về checkout chính → `git status --porcelain` ở đó phải sạch (không sạch → DỪNG, hỏi user) → `git checkout <base-branch>` → `git pull` (nhánh có upstream) → `git merge --no-ff <branch>` → chạy lại **đúng bộ lệnh của 09** trên commit merge, báo từng lệnh + exit code. Tất cả exit 0 → `git worktree remove <path>` (nếu có worktree) rồi `git branch -d <branch>`.
- `git pull` lỗi hoặc merge conflict → `git merge --abort` (nếu đang merge), báo user file conflict; không tự giải conflict, không xóa gì.
- Lệnh nào fail hoặc **chưa xác minh** (không chạy được) → không xóa gì; báo user nhánh gốc đang ở commit merge chưa đạt, kèm lệnh hoàn tác `git reset --keep ORIG_HEAD` (giữ thay đổi chưa commit, từ chối nếu chúng bị ghi đè) để **user** quyết, không tự chạy.

**2 — Push + PR/MR:** `git push -u origin <branch>`, rồi `gh pr create --base <base-branch>` (GitHub) hoặc `glab mr create --target-branch <base-branch>` (GitLab) với mô tả theo mẫu dưới. Push bị từ chối → DỪNG, báo user; **không** `--force`/`--force-with-lease`. Thiếu `gh`/`glab` hoặc chưa đăng nhập → đưa tiêu đề + mô tả PR để user tự tạo. Giữ worktree tới khi PR được merge (còn sửa theo review). Không bật auto-merge nếu user không yêu cầu.

**3 — Giữ nguyên:** báo đường dẫn worktree và tên nhánh; không làm gì thêm.

**Dọn sau khi PR/MR đã merge** (user quay lại yêu cầu dọn): xác nhận trạng thái merged bằng `gh pr view <branch> --json state` / `glab mr view <branch>`; chưa merged → không dọn. Kiểm `git -C <path> status --porcelain` và commit chưa push (`git log <branch>@{u}..<branch>`; upstream đã bị xóa → so `git rev-parse <branch>` với `headRefOid` của `gh pr view <branch> --json state,headRefOid`); có → liệt kê, hỏi user. Squash/rebase merge làm `git branch -d` từ chối → báo user và chỉ dùng `-D` khi user đồng ý.

**4 — Hủy:** liệt kê nhánh, worktree, các commit sẽ mất (`git log --oneline <base-sha>..<branch>`) **và** file chưa commit/chưa track sẽ mất (`git -C <path> status --porcelain --ignored`), rồi yêu cầu user **gõ chính xác** `discard <branch>`. Chỉ khi khớp: chuyển về checkout chính, `git checkout <base-branch>` nếu đang đứng trên `<branch>` → `git worktree remove --force <path>` (nếu có) → `git branch -D <branch>`.

**Thứ tự dọn dẹp:** luôn merge/push trước, xóa worktree sau, xóa nhánh cuối cùng. Không xóa worktree đang là thư mục làm việc hiện tại — chuyển về checkout chính trước.

## 5. Mẫu mô tả PR/MR
BR/ADR lấy từ spec và tech-design; đường dẫn test tìm bằng `git grep -ln "BR-<SLUG>-NN"` trong thư mục test (không thấy → ghi "chưa có" và quay về 08); không bịa ID hay đường dẫn. Sửa lỗi không có doc-id → bỏ dòng Spec, mục Business Rules và Quyết định kiến trúc; thay bằng mô tả lỗi + test tái hiện.
```markdown
## Tóm tắt
<1–3 câu: tính năng làm gì>

Spec: docs/agentic-workflow/specs/<doc-id>.md · Design: …/tech-designs/<doc-id>.md · Plan: …/plans/<doc-id>.md

## Business Rules
| BR | Mô tả ngắn | Test |
|---|---|---|
| BR-<SLUG>-01 | … | `path/to/test` |

## Quyết định kiến trúc
- ADR-<SLUG>-01 — …

## Bằng chứng verify (09)
<!-- Chép nguyên từ bảng REPORT của 09 trên HEAD này, kể cả dòng "chưa xác minh"; không điền tay. -->
| Lệnh | Exit code |
|---|---|
| `<lệnh đã chạy ở 09>` | `<exit code thật>` |

## Ghi chú review
<Minor còn ghi nợ, nếu có>
```

## 6. Sau khi ship
Nhắc user: khi feature lên môi trường đích, chuyển spec sang `completed` (chỉ user đổi).
