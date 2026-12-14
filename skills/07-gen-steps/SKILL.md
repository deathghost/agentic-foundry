---
name: gen-steps
description: >-
  Bước 07 — sinh step definitions / glue code cho file .feature sau khi hành vi đã được hiện thực: tái dùng step,
  API client, Page Object có sẵn; sinh theo tag loại test (@api/@web/@integration) và theo stack BDD của dự án
  (Cucumber-JVM, godog, cucumber-js/playwright-bdd…). Dùng khi: code đã xong qua 06/06b và có .feature cần chạy được.
  Trigger: "sinh step definitions", "glue code", "step defs", "chạy được feature file", "cucumber steps".
  KHÔNG dùng khi: chưa có .feature (→ 03), chưa hiện thực hành vi (→ 06/06b), viết unit test thông thường.
model: claude-sonnet-5-5
---
# Step 07: Gen-Steps — Sinh Step Definitions

## 0. Điều kiện
- Có `.feature` cho `<doc-id>` (tìm theo `@BR-<SLUG>-` trong `features/`) và hành vi đã được hiện thực (plan đã chạy xong).
- Đang ở worktree của feature.

## 1. Xác định stack BDD của dự án
Đọc cấu hình có sẵn, không tự chọn framework mới:
| Dấu hiệu | Stack | Rules |
|---|---|---|
| `io.cucumber` trong `pom.xml`/`build.gradle*` | Cucumber-JVM | `rules/java.md` |
| `github.com/cucumber/godog` trong `go.mod` | godog | `rules/golang.md` |
| `@cucumber/cucumber` hoặc `playwright-bdd` trong `package.json` | cucumber-js / playwright-bdd | `rules/typescript-jsx.md` |
Không có stack nào → DỪNG, hỏi user chọn và cách chạy; không tự cài dependency.

## 2. Quét glue code hiện có
Tìm step definitions, API client, Page Object, fixture đang dùng. Step có biểu thức trùng/khớp nhau sẽ gây "ambiguous step" — tái dùng step có sẵn, chỉ thêm step mới khi chưa có.

## 3. Sinh theo tag loại test
- `@api` → gọi qua API client/service có sẵn; assert trên response/trạng thái nghiệp vụ.
- `@web` → qua Page Object; locator theo role/label, không theo CSS phụ thuộc layout.
- `@integration` → dùng hạ tầng test thật của dự án (testcontainers, DB test); không mock hệ thống ngoài mà scenario muốn kiểm.
- Step thiếu tag loại test → hỏi user hoặc quay lại 03 bổ sung tag; không đoán.
- Step là lớp mỏng: dịch câu nghiệp vụ sang lời gọi; không chứa logic nghiệp vụ, không sleep cố định.
- Gắn comment `BR-<SLUG>-NN` ở step chính minh họa rule.

## 4. Kiểm tra
1. Compile/typecheck theo stack (`mvn -q test-compile`, `go vet ./...`, `tsc --noEmit`…).
2. Lint file mới bằng lệnh ở AGENTS.md §5 (kèm `--config`).
3. Chạy scenario của feature (lọc theo tag `@BR-<SLUG>-NN` hoặc file). Không còn step `undefined`/`pending`/`ambiguous`.
4. Scenario fail vì hành vi sai (không phải glue sai) → DỪNG, báo user: đó là lỗi hiện thực, quay lại 06; không sửa scenario cho khớp code.

## 5. Báo cáo
Liệt kê step mới/tái dùng, lệnh đã chạy + exit code, scenario pass/fail. Bước tiếp: `08-exec-review`.
