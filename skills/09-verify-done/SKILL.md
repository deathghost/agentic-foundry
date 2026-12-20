---
name: verify-done
description: >-
  Bước 09 — cổng xác minh Iron Law: chạy lại build/test/lint/typecheck/trace ngay trong lượt hiện tại, đọc exit code,
  đối chiếu với plan, rồi mới được báo hoàn thành. Bước này CHỈ ĐỌC VÀ BÁO CÁO: không sửa code, test, config, không commit.
  Dùng khi: trước khi nói "xong", "pass", "fixed"; trước commit, tạo PR/MR hoặc chuyển task; khi nhận báo cáo "xong" từ subagent.
  Trigger: "xong chưa", "báo hoàn thành", "done chưa", "chuẩn bị PR", "verify", "kiểm tra lại toàn bộ", "ready to ship".
  KHÔNG dùng khi: đang sửa lỗi (→ 06/06b), đang review code (→ 08).
model: claude-haiku-5-5
---
# Step 09: Verify-Done — Cổng Xác Minh Bằng Chứng

**IRON LAW: NO COMPLETION CLAIMS WITHOUT FRESH VERIFICATION EVIDENCE.** Chưa chạy lệnh xác minh trong lượt này thì không được nói nó pass.

**Bước này CHỈ ĐỌC VÀ BÁO CÁO.** Không sửa code, test, config hay tài liệu; không commit; không tạo PR/MR và không soạn sẵn tiêu đề/mô tả PR khi còn lệnh fail. Sửa lỗi thuộc `06-exec-plan` / `06b-subagent-driven-execution`, rồi qua lại `08-exec-review` trước khi verify lại. Sửa ngay trong bước verify sẽ bỏ qua review, và bằng chứng không còn "fresh" cho đúng mã đã được review.

## 1. IDENTIFY — xác định lệnh, theo thứ tự ưu tiên
1. **CI config** (`.github/workflows/*`, `.gitlab-ci.yml`, `Jenkinsfile`…) — nguồn có thẩm quyền: CI chạy gì thì verify chạy đúng cái đó.
2. Script của dự án: `Makefile`, `package.json` scripts, `pom.xml`/`build.gradle*`, `go.mod`.
3. Lệnh lint theo ngôn ngữ ở AGENTS.md §5 (luôn kèm `--config` của plugin).
4. Gate của plugin ở root dự án: `bash <PLUGIN_ROOT>/scripts/trace-coverage.sh <doc-id>` (Windows: `trace-coverage.ps1 -DocId <doc-id>`); có `.feature` thì thêm `check-bdd-tracing <doc-id>`. Dự án Go chạy `check-golangci-config` **trước** lint: config sai hoặc còn module path giả làm rule lint âm thầm mất tác dụng, nên lint "sạch" lúc đó không phải bằng chứng.

**Chọn lệnh khớp với lời tuyên bố:**
| Tuyên bố | Cần | Không đủ |
|---|---|---|
| Test pass | Output lệnh test: 0 fail | Lần chạy trước, "chắc pass" |
| Lint sạch | Output linter (kèm config): 0 lỗi | Test pass, lint từng file |
| Build ok | Lệnh build exit 0 | Lint pass, log trông ổn |
| Bug đã sửa | Test tái hiện bug giờ pass | Sửa code rồi "nghĩ là xong" |
| Đủ yêu cầu | Đối chiếu từng mục plan/BR | Test pass |
| Subagent báo xong | `git diff` thấy thay đổi + chạy lại test | Lời báo cáo của subagent |

## 2. RUN — chạy trong lượt này
Trước lệnh đầu tiên: ghi `git rev-parse HEAD` và `git status --porcelain -- . ':!.agentic/sdd'` (file trạng thái của workflow không tính là thay đổi). Cây có thay đổi chưa commit → vẫn chạy, nhưng mã vừa chạy không phải mã ở HEAD: kết quả tối đa là **chưa xác minh** cho HEAD đó; báo user commit rồi chạy lại 08 và 09.
Chạy trực tiếp từng lệnh, đầy đủ, không dùng kết quả cũ. Chạy **hết** các lệnh dù có lệnh fail giữa chừng.

## 3. READ — đọc toàn bộ output
Đọc exit code và số lỗi/số fail. Exit 0 nhưng output có "0 tests" hoặc "no packages" → coi là chưa xác minh.

## 4. Đối chiếu yêu cầu
- Đọc lại plan: mỗi task đã đánh dấu xong có commit tương ứng (`git log`).
- Báo cáo "xong" của subagent: xem `git diff <base>..HEAD` để thấy thay đổi có thật.
- Không tuyên bố "đủ yêu cầu" chỉ vì test pass; trace-coverage đạt mới là bằng chứng mỗi BR có code + test.

## 5. REPORT
| Lệnh | Exit code | Kết quả (số pass/fail/lỗi) |
|---|---|---|

**Lưu báo cáo** (mọi lượt, đạt hay không) vào `.agentic/sdd/verify-<HEAD7>.md` ở root worktree (`<HEAD7>` = `git rev-parse --short=7 HEAD`) — đây là bằng chứng `10-ship` đọc. Chưa có `.agentic/sdd/.gitignore` → tạo trước, nội dung một dòng `*`: thư mục tự ẩn khỏi git, không bị commit và không làm bẩn cây. Không ghi vào `.git/` (Claude Code và sandbox của Codex chặn).
```
head: <git rev-parse HEAD, đủ 40 ký tự>
tree: clean | dirty (<số file>)
result: pass | fail | unverified
```
rồi bảng trên. `result: pass` chỉ khi `tree: clean` và mọi lệnh exit 0; có lệnh fail → `fail`; còn lại (cây bẩn, lệnh không chạy được, "0 tests") → `unverified`.

- **Tất cả exit 0** → báo hoàn thành kèm bảng trên. Bước tiếp: `10-ship`. Hỏi user có muốn chuyển spec sang `completed` không — chỉ user đổi trạng thái này.
- **Có lệnh fail** → KHÔNG báo hoàn thành. Với từng lệnh fail: lệnh, exit code, đoạn lỗi chính, dấu vân tay (`<lệnh> | <test/lỗi đầu tiên>`), hướng sửa đề xuất (chỉ mô tả, không áp dụng). Nêu rõ: quay lại 06 để sửa, rồi chạy lại 08 và 09.
  - **Đếm số lần quay theo doc-id**, tính mọi lần 09 fail dù lệnh fail khác nhau (dấu vân tay chỉ để mô tả lỗi, không để đếm). Đếm từ sổ, không từ trí nhớ: append `verify-cycle <n>/2 | <doc-id> | <dấu vân tay các lệnh fail>` vào `.agentic/sdd/<doc-id>/progress.md` (tạo nếu chưa có; sổ cũ ở `$(git rev-parse --git-dir)/agentic-sdd/<doc-id>/progress.md` nếu có thì đếm cả hai; run-plan-loop dùng `verifyCycles` trong `loop.md`). Ghi sổ và file `verify-<HEAD7>.md` (cùng `.agentic/sdd/.gitignore`) là những thứ duy nhất 09 được ghi (đều trong `.agentic/sdd/`, không thuộc mã); không phải sửa code, test hay config.
  - Lần fail này làm `n` vượt 2 (đã quay 2 lần) → **không** đề xuất quay lại; báo user dừng theo `skills/08-exec-review/references/fix-loop-limits.md` (mục "Báo user khi dừng"), kèm danh sách dấu vân tay của mọi lần fail.
- **Lệnh không chạy được** (thiếu tool, sandbox/quyền chặn) → ghi **chưa xác minh** kèm lý do. Không coi là đạt, không đổi lệnh hay cấu hình để "cho chạy được".

## Red flags — dừng lại
- Dùng "chắc", "có lẽ", "có vẻ" khi nói về kết quả.
- Thấy hài lòng trước khi chạy lệnh ("Xong rồi!", "Ổn!").
- Tin báo cáo của subagent mà không xem diff.
- Sửa "một chỗ nhỏ" ngay trong bước verify.
- "Chỉ lần này thôi", "mệt rồi, cho qua".
