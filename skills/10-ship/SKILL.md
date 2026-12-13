---
name: ship
description: Step 10 — Finalize branch after verify-done passes: local merge, push + MR/PR via glab/gh, keep, or discard + worktree cleanup.
model: claude-haiku-5-5
---
# Step 10: Ship — Hoàn tất & Tạo PR/MR

1. **Precondition:** Bắt buộc đã pass `09-verify-done` trên cây mã nguồn hiện tại.
2. Kiểm tra trạng thái git (`GIT_DIR` vs `GIT_COMMON`, base branch từ `./scripts/resolve-base-sha.sh`).
3. Trình bày 4 lựa chọn cho user:
   - **Option 1 (Merge local):** Checkout base branch, pull, merge, chạy lại `verify-done` trên cây sau merge, xóa branch/worktree.
   - **Option 2 (Push + PR/MR):** Push branch lên remote, tạo PR/MR qua `gh` hoặc `glab` kèm tóm tắt `BR-ID` & kết quả verify, dọn worktree.
   - **Option 3 (Keep):** Giữ nguyên branch/worktree để user xử lý tiếp.
   - **Option 4 (Discard):** Hủy thay đổi và dọn worktree (cần xác nhận rõ từ user).
