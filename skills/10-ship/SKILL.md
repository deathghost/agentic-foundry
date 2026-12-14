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

## 1. Điều kiện
- `09-verify-done` đã đạt trên **HEAD hiện tại** trong phiên này. HEAD đổi sau lần verify → chạy lại 09.
- Chạy lại bộ test của dự án ngay trước khi ship. Fail → DỪNG, báo user, không đưa lựa chọn.

## 2. Xác định ngữ cảnh git
```bash
git rev-parse --git-dir; git rev-parse --git-common-dir   # khác nhau → đang ở worktree
git branch --show-current
bash scripts/resolve-base-sha.sh                           # base để so sánh
git status --porcelain                                     # phải sạch
```
Còn thay đổi chưa commit → hỏi user, không tự commit.

## 3. Đưa đúng 4 lựa chọn
1. **Merge local** vào nhánh gốc.
2. **Push + tạo PR/MR**.
3. **Giữ nguyên** nhánh và worktree.
4. **Hủy** nhánh và worktree.

## 4. Thực hiện
**1 — Merge local:** về checkout chính → `git checkout <base>` → `git pull` → `git merge --no-ff <branch>` → chạy lại test trên kết quả merge. Pass → `git worktree remove <path>` rồi `git branch -d <branch>`. Fail → dừng, báo user, không xóa gì.

**2 — Push + PR/MR:** `git push -u origin <branch>`, rồi `gh pr create` (GitHub) hoặc `glab mr create` (GitLab) với mô tả theo mẫu dưới. Giữ worktree tới khi PR được merge (còn sửa theo review). Không bật auto-merge nếu user không yêu cầu.

**3 — Giữ nguyên:** báo đường dẫn worktree và tên nhánh; không làm gì thêm.

**4 — Hủy:** liệt kê nhánh, worktree, các commit sẽ mất (`git log --oneline <base>..<branch>`), rồi yêu cầu user **gõ chính xác** `discard <branch>`. Chỉ khi khớp: `git worktree remove --force <path>` → `git branch -D <branch>`.

**Thứ tự dọn dẹp:** luôn merge/push trước, xóa worktree sau, xóa nhánh cuối cùng. Không xóa worktree đang là thư mục làm việc hiện tại — chuyển về checkout chính trước.

## 5. Mẫu mô tả PR/MR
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
| Lệnh | Exit code |
|---|---|
| `go test ./...` | 0 |
| `golangci-lint run --config linters/.golangci.yml ./...` | 0 |
| `trace-coverage <doc-id>` | 0 |

## Ghi chú review
<Minor còn ghi nợ, nếu có>
```

## 6. Sau khi ship
Nhắc user: khi feature lên môi trường đích, chuyển spec sang `completed` (chỉ user đổi).
