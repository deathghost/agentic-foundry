---
name: ship
description: >-
  Bước 10 — chốt nhánh sau khi 09-verify-done đạt: chạy lại test, đưa 4 lựa chọn (merge local / push + PR/MR /
  giữ nguyên / hủy), tạo PR/MR kèm danh sách BR và bằng chứng verify, rồi dọn worktree đúng thứ tự.
  Dùng khi: verify-done vừa đạt và cần đưa code đi tiếp; hoặc giữ, hủy nhánh, dọn worktree sau khi PR/MR đã merge (không cần 09).
  Trigger: "tạo PR", "tạo MR", "merge", "ship", "push nhánh", "dọn worktree", "hủy nhánh", "finish branch".
  KHÔNG dùng khi: cần merge hoặc tạo PR/MR mà 09 chưa đạt trên đúng HEAD hiện tại (→ 09), còn finding Critical/Important (→ 08);
  xử lý review comment trên PR/MR (→ receiving-code-review).
model: claude-haiku-5-5
---
# Step 10: Ship — Hoàn tất & Tạo PR/MR

## 1. Xác định nhánh đích và worktree
Phiên có thể đang đứng ở checkout chính hay một worktree khác, không phải worktree của nhánh cần ship. Xác định đích trước, rồi mọi lệnh kiểm chạy trên đích bằng `git -C <path>`.
- **`<branch>`:** nhánh user nêu trong yêu cầu; không nêu → nhánh đang đứng (`git branch --show-current`). Đang đứng ở `<base-branch>`, detached HEAD, hoặc không chắc user nói nhánh nào → liệt kê `git worktree list` và `git branch --no-merged <base-branch>`, hỏi user; không đoán.
- **`<path>`:** trong `git worktree list --porcelain`, khối có `branch refs/heads/<branch>` cho dòng `worktree <path>`. **`<main-path>`** (checkout chính) là dòng `worktree` đầu tiên.
  - `<path>` = `<main-path>` → nhánh không có worktree riêng: bỏ các bước `git worktree remove` bên dưới.
  - Nhánh không được checkout ở đâu (chỉ có ref) → DỪNG, hỏi user checkout nhánh để kiểm (vd. `git worktree add <path> <branch>`); không tự chuyển nhánh của checkout đang có việc.
```bash
git worktree list --porcelain                                    # <path>, <main-path>
git -C <path> rev-parse HEAD                                     # <head>
git -C <path> rev-parse --absolute-git-dir                       # <git-dir>: có thể còn agentic-sdd/ của bản plugin cũ
git -C <path> status --porcelain -- . ':!.agentic/sdd'           # phải sạch
(cd <path> && bash <PLUGIN_ROOT>/scripts/resolve-base-sha.sh)    # <base-sha>; Windows: resolve-base-sha.ps1
```
- **Hai biến khác nhau:** `<base-branch>` là **tên** nhánh gốc (`main`/`master`; repo có cả hai hoặc không có nhánh nào → hỏi user) dùng cho checkout, merge, PR. `<base-sha>` là **commit** merge-base chỉ dùng để xem log/diff (`git log --oneline <base-sha>..<branch>`). Không bao giờ `git checkout <base-sha>` (ra detached HEAD, merge vào đó là mất).
- `<branch>` bằng `<base-branch>` → DỪNG, hỏi user; không có nhánh tính năng để ship.

- **`<sdd>` — nơi có bằng chứng của 08 và 09:** `<path>/.agentic/sdd`. File cần tìm không có ở đó → tìm tiếp trong `<git-dir>/agentic-sdd` (bản plugin cũ ghi ở đây). Có ở cả hai → dùng file trong `<path>/.agentic/sdd`.

## 2. Điều kiện (cho lựa chọn 1 và 2)
Giữ nguyên (3), Hủy (4) và Dọn sau khi PR/MR đã merge (mục 4) không cần các điều kiện này; Hủy vẫn cần xác nhận `discard <branch>`.
- Cây làm việc của đích sạch (`git -C <path> status --porcelain -- . ':!.agentic/sdd'` rỗng). Có thay đổi chưa commit → hỏi user, không tự commit; user commit hoặc stash xong thì HEAD đã khác → chạy lại 08 và 09.
- `09-verify-done` đạt trên đúng HEAD này. Bằng chứng là file `<sdd>/verify-<head7>.md` (`<head7>` = `git -C <path> rev-parse --short=7 HEAD`): đạt khi file tồn tại, `head:` bằng `<head>`, `tree: clean`, `result: pass`. Không có file, `head:` lệch, `tree: dirty`, `result: fail`/`unverified` → DỪNG, quay về 09 (lời user "đã verify rồi" không thay được file).
- `08-exec-review` đạt trên đúng HEAD này. Bằng chứng duy nhất là file `<sdd>/review-<head7>.md` (đọc **trước khi** xóa worktree — file mất cùng worktree). Đạt khi: file tồn tại, dòng `head:` bằng `<head>`, `verdict: Ready to merge`, và `open: 0 critical, 0 important, 0 unverified`.
  - Không có file, `head:` lệch, hoặc chỉ có file `.diff` (gói review, không phải kết quả) → DỪNG, quay về 08.
  - `Ready with fixes` / `Not ready`, hoặc còn finding/gate chưa xác minh → DỪNG, quay về 08 (sửa qua 06); không ship với lý do "chỉ còn ít".
- Ngay trước khi ship, chạy lại các lệnh test có trong bảng của `verify-<head7>.md` **trong `<path>`**, báo từng lệnh + exit code. Fail, không chạy được, hoặc "0 tests" → điều kiện không đạt: không merge, không push.

**User muốn merge hoặc tạo PR/MR mà một điều kiện ở trên không đạt** → nêu điều kiện thiếu và bước cần quay lại (08 hoặc 09; test fail → 06), chỉ đưa lựa chọn 3 và 4, rồi dừng lượt. User đã chỉ định merge hay PR cũng không thực hiện.

## 3. Đưa đúng 4 lựa chọn — rồi chờ user chọn
Thứ tự cố định: mục 1 (xác định đích) → kiểm **toàn bộ** mục 2, gồm chạy lại test → rồi mới đưa lựa chọn. Mục 2 đạt → đưa 4 lựa chọn; không đạt → chỉ đưa 3 và 4 kèm điều kiện thiếu. Áp dụng cả khi yêu cầu mơ hồ.
1. **Merge local** vào nhánh gốc.
2. **Push + tạo PR/MR**.
3. **Giữ nguyên** nhánh và worktree.
4. **Hủy** nhánh và worktree.

**Luật cứng:** chưa có lựa chọn rõ của user thì không merge, push, mở PR/MR hay xóa gì. Yêu cầu mơ hồ ("ship đi", "xong rồi", "chốt nhánh") → đưa 4 lựa chọn và **dừng lượt**. User đã nêu đích danh hành động ("tạo PR", "merge vào main") → coi là đã chọn lựa chọn đó, vẫn kiểm đủ mục 2. Hủy không bao giờ được suy ra; luôn cần `discard <branch>`.

## 4. Thực hiện
**Nhánh đã có PR/MR đang mở** (kiểm `gh pr view <branch> --json state,url,headRefOid` / `glab mr view <branch>` trước lựa chọn 1): "merge", "merge PR #N" nghĩa là merge **trên PR**, không phải merge local. Merge local khi PR đang mở chỉ khi user nói rõ "merge local".
- `headRefOid` của PR khác `<head>` → DỪNG: PR có commit chưa qua mục 2.
- `gh pr merge <branch> --match-head-commit <head>` / `glab mr merge <branch> --sha <head>`, phương thức (`--merge`/`--squash`/`--rebase`) theo quy ước repo, không rõ → hỏi user. Repo chặn merge (cần review, check fail) → báo lý do; không vượt bằng `--admin`.
- Xong → `git -C <main-path> pull --ff-only` trên `<base-branch>`, rồi theo "Dọn sau khi PR/MR đã merge".

**1 — Merge local:** về `<main-path>` → `git -C <main-path> status --porcelain` phải sạch (không sạch → DỪNG, hỏi user) → `git checkout <base-branch>` → `git pull` (nhánh có upstream) → `git merge --no-ff <branch>` → chạy lại **đúng bộ lệnh của 09** trên commit merge, báo từng lệnh + exit code. Tất cả exit 0 → `git worktree remove <path>` (nếu có worktree) rồi `git branch -d <branch>` (qua bước "Trước khi xóa worktree" bên dưới).
- `git pull` lỗi hoặc merge conflict → `git merge --abort` (nếu đang merge), báo user file conflict; không tự giải conflict, không xóa gì.
- Lệnh nào fail hoặc **chưa xác minh** (không chạy được) → không xóa gì; báo user nhánh gốc đang ở commit merge chưa đạt, kèm lệnh hoàn tác `git reset --keep ORIG_HEAD` (giữ thay đổi chưa commit, từ chối nếu chúng bị ghi đè) để **user** quyết, không tự chạy.

**2 — Push + PR/MR:** trước hết kiểm PR/MR của nhánh: `gh pr view <branch> --json state,url,baseRefName` / `glab mr view <branch>`.
- **Đang mở** → không tạo PR mới. Commit mới chỉ được push sau khi mục 2 đạt trên HEAD mới (08 + 09 chạy lại). `git -C <path> push origin <branch>` (không `--force`), rồi cập nhật bằng chứng: đọc mô tả hiện tại ra file (`gh pr view <branch> --json body -q .body` / `glab mr view <branch>`), **chỉ** thay mục `## Bằng chứng verify (09)` bằng bảng của HEAD mới, giữ nguyên phần còn lại, rồi `gh pr edit <branch> --body-file <file>` / `glab mr update <branch> --description "$(cat <file>)"`. Báo URL PR và HEAD mới.
- **Đã merged/closed** → không push lên nhánh đó, không reopen; báo user và hỏi có tạo nhánh + PR mới không.
- **Review comment / yêu cầu sửa trên PR** → không thuộc bước này: chuyển `receiving-code-review` (sửa qua 06, rồi 08 → 09), xong mới quay lại đây để push.
- **Chưa có PR** → `git -C <path> push -u origin <branch>`, rồi `gh pr create --head <branch> --base <base-branch> --title <tiêu đề> --body-file <file>` (GitHub) hoặc `glab mr create --source-branch <branch> --target-branch <base-branch> --title <tiêu đề> --description "$(cat <file>)"` (GitLab), mô tả theo mẫu dưới. Luôn ghi `--head`/`--source-branch`: thiếu thì CLI lấy nhánh đang đứng, có thể là `<base-branch>`. Push bị từ chối → DỪNG, báo user; **không** `--force`/`--force-with-lease`. Thiếu `gh`/`glab` hoặc chưa đăng nhập → đưa tiêu đề + mô tả PR để user tự tạo. Giữ worktree tới khi PR được merge (còn sửa theo review). Không bật auto-merge nếu user không yêu cầu.

**3 — Giữ nguyên:** báo đường dẫn worktree và tên nhánh; không làm gì thêm.

**Dọn sau khi PR/MR đã merge** (user quay lại yêu cầu dọn): xác nhận trạng thái merged bằng `gh pr view <branch> --json state` / `glab mr view <branch>`; chưa merged → không dọn. Kiểm `git -C <path> status --porcelain` và commit chưa push (`git log <branch>@{u}..<branch>`; upstream đã bị xóa → so `git rev-parse <branch>` với `headRefOid` của `gh pr view <branch> --json state,headRefOid`); có → liệt kê, hỏi user. Sạch → về checkout chính → `git worktree remove <path>` (qua bước "Trước khi xóa worktree") → `git branch -d <branch>`. Squash/rebase merge làm `git branch -d` từ chối → báo user và chỉ dùng `-D` khi user đồng ý.

**4 — Hủy:** liệt kê nhánh, worktree, các commit sẽ mất (`git log --oneline <base-sha>..<branch>`) **và** file chưa commit/chưa track sẽ mất (`git -C <path> status --porcelain --ignored`), cùng nhánh remote (`git ls-remote --heads origin <branch>`) và PR/MR đang mở nếu có — nói rõ Hủy chỉ xóa ở local, xóa nhánh remote hay đóng PR chỉ khi user yêu cầu riêng — rồi yêu cầu user **gõ chính xác** `discard <branch>`. Chỉ khi khớp: chuyển về checkout chính, `git checkout <base-branch>` nếu đang đứng trên `<branch>` → `git worktree remove --force <path>` (nếu có) → `git branch -D <branch>`.

**Trước khi xóa worktree** (mọi lựa chọn có `git worktree remove`): `git worktree remove` xóa luôn file bị ignore mà không hỏi, gồm thư mục trạng thái `.agentic/sdd/` (tiến độ 06b, báo cáo 08/09, `loop.md`), và xóa cả thư mục git riêng của worktree (sổ `agentic-sdd/` cũ nếu có).
- Chạy `git -C <path> status --porcelain --ignored` và xem `<path>/.agentic/sdd` cùng `<git-dir>/agentic-sdd`.
- Có dòng `!!` (vd. `.env`, file cấu hình local, dữ liệu test) hoặc sổ không rỗng → liệt kê, hỏi user giữ hay bỏ; giữ thì chép ra ngoài trước. Chỉ build output/cache tái tạo được (`bin/`, `dist/`, `node_modules/`, `__pycache__/`) thì ghi một dòng trong báo cáo rồi xóa tiếp.
- Hủy (4): danh sách này nằm luôn trong lần xin xác nhận `discard <branch>`, không hỏi hai lần.

**Thứ tự dọn dẹp:** luôn merge/push trước, xóa worktree sau, xóa nhánh cuối cùng. Không xóa worktree đang là thư mục làm việc hiện tại — chuyển về checkout chính trước. Không dùng `git worktree remove --force` ngoài lựa chọn 4 đã xác nhận.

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
<!-- Chép nguyên bảng trong verify-<head7>.md của <head>, kể cả dòng "chưa xác minh"; không điền tay. -->
| Lệnh | Exit code |
|---|---|
| `<lệnh đã chạy ở 09>` | `<exit code thật>` |

## Ghi chú review
<Minor còn ghi nợ, nếu có>
```

## 6. Sau khi ship
Nhắc user: khi feature lên môi trường đích, chuyển spec sang `completed` (chỉ user đổi).
